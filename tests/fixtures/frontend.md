React client, @/ resolves to src/. Booking and checkout both confirm bookings.
src/pages/booking/ui/Form.tsx: import { save } from '@/entities/booking'
src/entities/booking/index.ts: export { save } from './model/save'
src/entities/booking/model/save.ts: import { confirm } from '@/features/confirm'
src/entities/booking/@x/invoice.ts: export type { BookingId } from '../model/id'
src/entities/invoice/model/types.ts: import type { BookingId } from '@/entities/booking/@x/invoice'
Invoice must retain the booking identity. No reverse invoice dependency.
Availability and payment are separate services. Payment has no idempotency guarantee.
