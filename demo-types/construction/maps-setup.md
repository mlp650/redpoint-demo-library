# Maps setup (optional)

Maps configuration is stored as data inside the Salesforce Maps package, so it can't deploy with the kit.
The kit carries what Maps needs: every opportunity has a **Project Address** (Project_Address_RPDemo__c) and every
account a billing address. About 10-15 minutes per org.

1. **Maps Admin → Base Objects → New:** Opportunity, using the **Project Address** fields (street, city, state,
   postal code, country) as the address. Save and let it geocode.
2. **Layer: Construction Pipeline.** Marker layer on the Opportunity base object. Filter: Record Type = Construction,
   Stage not in (Awarded, Closed Lost). Color markers by Stage.
3. **Layer: Bids Due.** Same base object. Filter: Bid Due Date = next 30 days. One color.
4. **Layer: Won Work.** Same base object. Filter: Stage = Awarded. One color.
5. Optional: an Account base object on billing address, filtered to Record Type = Construction, colored by
   Organization Type.

Demo beat: show the pipeline layer across Wisconsin and Illinois, then the bids-due layer on top.
