# Feature-Sliced Design decisions

Map each frontend separately. Resolve route roots, workspace packages, aliases, exports and client/server boundaries before assigning roles. A Next.js app directory can be a router adapter. A Vue component directory alone proves no layer. Keep framework entry files thin where feasible and preserve SSR, hydration and per-request state isolation.

## Start with a page

For a booking screen keep its unique form, validation, loading and submit orchestration in pages/booking/{ui,model,api}. Name slices by product meaning and segments by purpose. Keep tests near their owner if conventions permit. Extract only when a second consumer or independent responsibility justifies a boundary. Record consumers, owner and cost of exposing a contract.

| Layer, high to low | Responsibility | Extraction check |
| --- | --- | --- |
| app | Router, providers, global composition | Does this wire the application? |
| pages | Route-level flows and local state | Can the entire workflow change with one screen? |
| widgets | Large independent UI blocks | Is this reused or one of several self-contained blocks? |
| features | Reusable user actions | Do multiple screens confirm a booking? |
| entities | Shared domain concepts | Do consumers agree on Booking identity and invariants? |
| shared | Foundation, UI primitives, transport | Can the client send requests without knowing booking rules? |

App and Shared use segments directly. Other layers group by slice then ui, model, api, lib or config as needed. Keep raw transport and generic retry in shared/api. Map DTOs and own cache keys near the domain consumer. Keep drafts local, server data under one cache owner and cross-slice coordination above the participants. Avoid mirroring query data in a global store. Pick libraries only after stack assessment.

## Trace imports

External consumers enter a slice through a narrow public API, e.g. import { BookingCard } from '@/entities/booking'. Export explicitly. Inside a slice prefer relative imports to implementation files to avoid cycles via its own barrel. Shared may expose separate entry points per utility or component. Across slices import strictly lower layers. For peer features compose from a page or merge inseparable behavior. Within App or Shared segment imports are allowed, still check cycles.

For an unavoidable entity relationship, entities/booking/@x/invoice.ts may explicitly export BookingId for entities/invoice only. Check the actual consumer, necessity and reverse edges. This exception does not authorize peer features, private paths or arbitrary entity imports.

Sources: [layers](https://feature-sliced.design/docs/reference/layers), [public API](https://feature-sliced.design/docs/reference/public-api), [Pages First](https://feature-sliced.design/docs/guides/migration/from-v2-0).
