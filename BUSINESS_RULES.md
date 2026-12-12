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
