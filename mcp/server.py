"""Read-only MCP tools for fleet data over Streamable HTTP."""

from __future__ import annotations

import os
from typing import Any

import jwt
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import AnyHttpUrl
from sqlalchemy import create_engine, text


DATABASE_URL = os.environ["DATABASE_URL"]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ISSUER = os.environ["JWT_ISSUER"]
JWT_AUDIENCE = os.environ["JWT_AUDIENCE"]
RESOURCE_URL = os.getenv("MCP_RESOURCE_URL", "http://localhost:8003/mcp")
ALLOWED_HOSTS = [value.strip() for value in os.getenv(
    "MCP_ALLOWED_HOSTS", "localhost:8003,127.0.0.1:8003"
).split(",") if value.strip()]

engine = create_engine(DATABASE_URL, pool_pre_ping=True)


class FleetTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            claims = jwt.decode(
                token,
                JWT_SECRET,
                algorithms=["HS256"],
                issuer=JWT_ISSUER,
                audience=JWT_AUDIENCE,
                options={"require": ["exp", "sub", "iss", "aud", "role"]},
            )
        except jwt.PyJWTError:
            return None

        subject = claims.get("sub")
        role = claims.get("role")
        if not isinstance(subject, str) or not subject.strip():
            return None
        if role not in {"admin", "driver", "mechanic", "customer"}:
            return None

        scopes = []
        if role in {"admin", "driver", "mechanic"}:
            scopes.append("fleet:read")
        if role in {"admin", "mechanic"}:
            scopes.append("workshop:read")
        return AccessToken(
            token=token,
            client_id=subject,
            subject=subject,
            scopes=scopes,
            expires_at=int(claims["exp"]),
            resource=JWT_AUDIENCE,
            claims={"role": role},
        )


mcp = MCPServer(
    "Smart Transportation Fleet",
    instructions=(
        "Read-only fleet and workshop data. Never claim to make operational changes. "
        "Drivers can read fleet summaries; admins and mechanics can also search work orders."
    ),
    token_verifier=FleetTokenVerifier(),
    auth=AuthSettings(
        issuer_url=AnyHttpUrl(JWT_ISSUER),
        resource_server_url=AnyHttpUrl(RESOURCE_URL),
        required_scopes=[],
        scopes_supported=["fleet:read", "workshop:read"],
        validate_token_resource=False,
    ),
)


def _require_scope(scope: str) -> AccessToken:
    access_token = get_access_token()
    if access_token is None or scope not in access_token.scopes:
        raise ToolError("This identity is not allowed to read the requested fleet data.")
    return access_token


@mcp.tool()
def list_fleet_vehicles(limit: int = 50) -> list[dict[str, Any]]:
    """List registered vehicles. Limit is capped at 100 rows."""
    _require_scope("fleet:read")
    if limit < 1:
        raise ToolError("limit must be between 1 and 100")
    with engine.connect() as connection:
        rows = connection.execute(text(
            "SELECT id, fleet_number, make_model, registration, active "
            "FROM vehicles ORDER BY fleet_number LIMIT :limit"
        ), {"limit": min(limit, 100)}).mappings().all()
    return [dict(row) for row in rows]


@mcp.tool()
def search_work_orders(status: str = "open", severity: str = "", limit: int = 50) -> list[dict[str, Any]]:
    """Search workshop orders by status and optional defect severity."""
    _require_scope("workshop:read")
    allowed_statuses = {"open", "in_progress", "completed", "all"}
    allowed_severities = {"", "low", "medium", "high", "critical"}
    if status not in allowed_statuses or severity not in allowed_severities:
        raise ToolError("Unsupported status or severity filter")
    if limit < 1:
        raise ToolError("limit must be between 1 and 100")

    clauses = []
    params: dict[str, Any] = {"limit": min(limit, 100)}
    if status != "all":
        clauses.append("wo.status = :status")
        params["status"] = status
    if severity:
        clauses.append("d.severity = :severity")
        params["severity"] = severity
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = text(f"""
        SELECT wo.id, v.fleet_number, d.description, d.severity, wo.status,
               wo.assigned_to, wo.created_at, wo.completed_at
        FROM work_orders wo
        JOIN vehicles v ON v.id = wo.vehicle_id
        JOIN vehicle_defects d ON d.id = wo.defect_id
        {where}
        ORDER BY CASE d.severity WHEN 'critical' THEN 0 WHEN 'high' THEN 1
                 WHEN 'medium' THEN 2 ELSE 3 END, wo.created_at DESC
        LIMIT :limit
    """)
    with engine.connect() as connection:
        rows = connection.execute(query, params).mappings().all()
    return [dict(row) for row in rows]


@mcp.tool()
def get_vehicle_maintenance_summary(fleet_number: str) -> dict[str, Any]:
    """Read one vehicle's recent inspection and open-work-order summary."""
    _require_scope("fleet:read")
    with engine.connect() as connection:
        vehicle = connection.execute(text("""
            SELECT id, fleet_number, make_model, registration, active
            FROM vehicles WHERE fleet_number = :fleet_number
        """), {"fleet_number": fleet_number}).mappings().first()
        if vehicle is None:
            raise ToolError("Vehicle not found")
        summary = connection.execute(text("""
            SELECT
              (SELECT count(*) FROM vehicle_inspections i WHERE i.vehicle_id = :vehicle_id) AS inspection_count,
              (SELECT max(i.created_at) FROM vehicle_inspections i WHERE i.vehicle_id = :vehicle_id) AS last_inspection_at,
              (SELECT count(*) FROM work_orders wo WHERE wo.vehicle_id = :vehicle_id AND wo.status <> 'completed') AS open_work_orders
        """), {"vehicle_id": vehicle["id"]}).mappings().one()
    return {**dict(vehicle), **dict(summary)}


app = mcp.streamable_http_app(
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=ALLOWED_HOSTS,
    )
)
