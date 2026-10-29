# Foundation

`RPDemo_Key__c` on Account, Contact, Opportunity (external ID, unique) and Activity (plain text, since activity
fields can't be external IDs). Every demo type loads and resets its data by these keys.

The foundation has no permission set of its own: each demo type's permission set grants access to these fields.
Deployed automatically by each demo type's installer.
