# Business rules

- Trips have 1–80 seats and positive fare in integer minor units.
- Each trip/seat can have one active hold or confirmed booking.
- Holds expire after `HOLD_SECONDS` (600 seconds by default).
- An expired hold cannot be confirmed and does not block a new claim.
- Only active holds can transition to booked.
- The authenticated customer identity is the validated JWT `sub`; caller-supplied customer identity fields are rejected.
- Only the customer who owns a hold can confirm or cancel it. Missing and non-owned hold identifiers both return 404.
- Repeating confirmation by the owner after booking returns the booked result without a second transition or audit event.
- The owner may cancel an active hold or booked reservation; cancellation releases the seat and repeated cancellation returns the cancelled result.
- No cancellation deadline, fee or refund policy is defined because the business-domain research source was unavailable; this implementation does not invent one.
- Trip creation requires the `admin` JWT role. Trip search and availability remain public.
- Successful trip creation, hold creation, confirmation and cancellation write an audit event in the same database transaction. Events contain actor/action/entity and allowlisted metadata only, never bearer tokens.
- Fleet numbers and registration identifiers are unique. Only admins register vehicles.
- Drivers submit inspections for active fleet vehicles with non-negative odometer readings and a non-empty checklist. Drivers may read only inspections they submitted; admins and mechanics may read all inspections.
- Every inspection defect has a bounded severity (`low`, `medium`, `high`, `critical`) and atomically creates one open work order for that vehicle.
- Mechanics and admins may assign and update work orders. Completion records a timestamp; completed work orders cannot be reopened. Fleet registration, inspection submission and work-order updates are audited transactionally.
# Maintenance knowledge and reporting

- Only admins can ingest or rebuild data-mart facts. Knowledge documents declare permitted roles; retrieval and document listing enforce that ACL.
- Knowledge answers are grounded in retrieved chunks and include citations. The service refuses recognized prompt-injection requests and queries below the configured evidence score. The local mode returns extractive text and does not invoke a language model.
- MCP exposes read-only fleet/workshop data. Fleet summaries require the `fleet:read` scope; detailed work orders additionally require `workshop:read` (admin/mechanic roles). MCP calls never change operational state.
- Daily analytics are grouped by the database timestamp's date and can be rebuilt over at most 366 days per request.
