# Commercial Services: Salesforce Maps setup

Maps layers are records, not configuration, so they don't install with the demo type. These are the layers the
ExServ demo used (`archive/exserv/data/33_maps_marker_layers.csv`), rebuilt for the demo type's fields. About
10 minutes. In the RedPoint Commercial Services app, open **Maps** (App Launcher > Maps), then **Layers > New > Markers**.

| # | Layer | Object | Filter | Marker |
|---|---|---|---|---|
| 1 | Buildings | Account | Record Type = Building | Gray, building icon. Tooltip: Number of Floors, Current Tenant, Property Manager |
| 2 | Tenants by Grade | Account | Record Type = Tenant | Color by Account Grade (A green, B blue, C orange, D red). Tooltip: Current Suite, Lease Expiration |
| 3 | Lease Expirations | Account | Record Type = Tenant AND Lease Expiration = NEXT 180 DAYS | Purple. Tooltip: Lease Expiration, Current Building, Target Move Date |
| 4 | Open Pipeline | Opportunity | Record Type = Commercial Project AND Closed = False | Red. Tooltip: Stage, Amount, Crew Size, Estimated Days, Trucks Required. Plot on: Building's billing address |
| 5 | Projects In Delivery | Work Order | Status not equal to Completed, Closed | Orange square (so it sits next to the building pin, not on top). Tooltip: Subject, Status, Start Date |
| 6 | Listing Service Leads | Lead | Lead Source = Listing Service AND Status starts with Open | Green. Tooltip: Company, Property Listing Id, Status |

Save each layer in a folder named **Commercial Services**. Then turn layers on in this order for the story:
Buildings → Tenants by Grade → Open Pipeline → Projects In Delivery → Listing Service Leads → Lease Expirations.

**The zoom:** downtown Dallas. A crew working at one tower, and one block over a building with leads nobody has
called, a tenant whose lease is ending, and open deals: "now you have a reason to go next door."
