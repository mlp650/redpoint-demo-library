from lib import *
from objects import CP, PH, FIELDS
from ui import OUR_RTS, SDO_RTS
from ui2 import LAYOUTS

class Page:
    def __init__(s): s.regions = []; s.n = 0
    def uid(s, base): s.n += 1; return f'{base}{s.n}'
    @staticmethod
    def prop(name, value=None, values=None):
        if values is not None:
            items = ''.join(f'<valueListItems><value>{esc(v)}</value></valueListItems>' for v in values)
            return f'<componentInstanceProperties><name>{name}</name><valueList>{items}</valueList></componentInstanceProperties>'
        if value is None: return f'<componentInstanceProperties><name>{name}</name></componentInstanceProperties>'
        return f'<componentInstanceProperties><name>{name}</name><value>{esc(value)}</value></componentInstanceProperties>'
    def comp(s, name, props=()):
        return f'<itemInstances><componentInstance>{"".join(props)}<componentName>{name}</componentName><identifier>{s.uid(name.replace(":", "_") + "_")}</identifier></componentInstance></itemInstances>'
    def fld(s, api, behavior='none'):
        return (f'<itemInstances><fieldInstance><fieldInstanceProperties><name>uiBehavior</name><value>{behavior}</value></fieldInstanceProperties>'
                f'<fieldItem>Record.{api}</fieldItem><identifier>{s.uid("Record" + api.replace("_", "") + "Field")}</identifier></fieldInstance></itemInstances>')
    def region(s, name, items, rtype='Region'):
        s.regions.append(f'<flexiPageRegions>{"".join(items)}<name>{name}</name><type>{rtype}</type></flexiPageRegions>')
        return name
    def facet(s, items): return s.region(s.uid('Facet-mfg-'), items, 'Facet')
    def section(s, label, left, right=None):
        cols = [s.comp('flexipage:column', [Page.prop('body', s.facet(left))])]
        if right is not None: cols.append(s.comp('flexipage:column', [Page.prop('body', s.facet(right))]))
        return s.comp('flexipage:fieldSection', [Page.prop('columns', s.facet(cols)), Page.prop('horizontalAlignment', 'false'), Page.prop('label', label)])
    def tabs(s, tabs, active=0):
        t = []
        for i, (title, items) in enumerate(tabs):
            props = ([Page.prop('active', 'true')] if i == active else []) + [Page.prop('body', s.facet(items)), Page.prop('title', title)]
            t.append(s.comp('flexipage:tab', props))
        return s.comp('flexipage:tabset', [Page.prop('label', 'Tabs'), Page.prop('tabs', s.facet(t))])
    def save(s, name, label, sobject, template, ptype='RecordPage'):
        sob = f'\n    <sobjectType>{sobject}</sobjectType>' if sobject else ''
        body = '\n    '.join(s.regions) + f'\n    <masterLabel>{esc(label)}</masterLabel>{sob}\n    <template>\n        <name>{template}</name>\n    </template>\n    <type>{ptype}</type>'
        write(f'{P}/flexipages/{name}.flexipage-meta.xml', wrap('FlexiPage', '    ' + body))
        add('FlexiPage', name)

def highlights(p): return p.comp('force:highlightsPanel', [Page.prop('collapsed', 'false'), Page.prop('enableActionsConfiguration', 'false'), Page.prop('hideChatterActions', 'false'), Page.prop('numVisibleActions', '3')])
def path(p): return p.comp('runtime_sales_pathassistant:pathAssistant', [Page.prop('hideUpdateButton', 'false'), Page.prop('variant', 'linear')])
def activity(p): return p.comp('runtime_sales_activities:activityPanel', [Page.prop('showLegacyActivityComposer', 'false')])
def rel(p, parent, api, rows='10'):
    return p.comp('force:relatedListSingleContainer', [Page.prop('parentFieldApiName', parent), Page.prop('relatedListApiName', api),
                  Page.prop('relatedListComponentOverride', 'NONE'), Page.prop('rowsToDisplay', rows), Page.prop('showActionBar', 'true')])
def detail(p): return p.comp('force:detailPanel')
TEMPLATE = 'flexipage:recordHomeTemplateDesktop'

def simple_page(name, label, sobject, related, with_path=False, with_activity=True):
    p = Page()
    p.region('header', [highlights(p)] + ([path(p)] if with_path else []))
    p.region('main', [p.tabs([('Standard.Tab.detail', [detail(p)]), ('Standard.Tab.relatedLists', [rel(p, f'{sobject}.Id', r) for r in related])])])
    if with_activity: p.region('sidebar', [activity(p)])
    else: p.region('sidebar', [])
    p.save(name, label, sobject, TEMPLATE)

# ---------- Account: Overview / Purchasing / Opportunities and quotes ----------
def drl(p, api, label, fields, actions=(), rows='10'):
    props = []
    if actions: props.append(Page.prop('actionNames', values=list(actions)))
    props += [Page.prop('adminFilters'), Page.prop('maxRecordsToDisplay', rows), Page.prop('parentFieldApiName', 'Account.Id'),
              Page.prop('relatedListApiName', api), Page.prop('relatedListDisplayType', 'ADVGRID'),
              Page.prop('relatedListFieldAliases', values=fields), Page.prop('relatedListLabel', label),
              Page.prop('showActionBar', 'true'), Page.prop('sortFieldAlias', '__DEFAULT__'), Page.prop('sortFieldOrder', 'Default')]
    return p.comp('lst:dynamicRelatedList', props)
p = Page()
p.region('header', [highlights(p)])
ro = 'readonly'
overview = [
    p.section('Account Information', [p.fld('Name', 'required'), p.fld('OwnerId'), p.fld('Industry'), p.fld('Divisions_RPDemo__c', ro),
                                      p.fld('Relationship_Summary_RPDemo__c')],
              [p.fld('Phone'), p.fld('Website'), p.fld('BillingAddress')]),
    p.section('Customer Grade', [p.fld('Customer_Grade_RPDemo__c', ro), p.fld('Customer_Score_Display_RPDemo__c', ro), p.fld('Buying_Trend_Display_RPDemo__c', ro),
                                 p.fld('Margin_vs_Target_Display_RPDemo__c', ro), p.fld('Last_Ordered_Display_RPDemo__c', ro),
                                 p.fld('Account_Size_Display_RPDemo__c', ro)],
              [p.fld('Relationship_Strength_RPDemo__c'), p.fld('Growth_Potential_RPDemo__c'), p.fld('Competitive_Pressure_RPDemo__c')])]
purchasing = [
    p.comp('c:mfgErpCardsRPDemo'),
    drl(p, 'Customer_Products_RPDemo__r', 'Customer Products',
        ['NAME', 'Last_Order_Date_RPDemo__c', 'Lbs_Last_12_Months_RPDemo__c', 'Lbs_Prior_12_Months_RPDemo__c', 'Trend_RPDemo__c',
         'Margin_per_Lb_12_Months_RPDemo__c', 'Target_Margin_per_Lb_RPDemo__c'], rows='10')]
related = [drl(p, 'Contacts', 'Key Contacts', ['FULL_NAME', 'Customer_Role_RPDemo__c', 'CONTACT.TITLE', 'CONTACT.PHONE1'], ['NewContact']),
           drl(p, 'Opportunities', 'Opportunities', ['OPPORTUNITY.NAME', 'OPPORTUNITY.RECORDTYPE', 'OPPORTUNITY.STAGE_NAME', 'OPPORTUNITY.AMOUNT',
                                                     'Estimated_Annual_Volume_Lbs_RPDemo__c', 'OPPORTUNITY.CLOSE_DATE'], ['NewOpportunity']),
           rel(p, 'Account.Id', 'AttachedContentNotes', '5')]
p.region('main', [p.tabs([('Overview', overview), ('Purchasing', purchasing), ('Standard.Tab.relatedLists', related)])])
p.region('sidebar', [activity(p)])
p.save('MFG_Account_RPDemo', 'MFG Customer (RPDemo)', 'Account', TEMPLATE)

simple_page('MFG_Contact_RPDemo', 'MFG Contact (RPDemo)', 'Contact', ['Opportunities', 'AttachedContentNotes'])
simple_page('MFG_Lead_RPDemo', 'MFG Lead (RPDemo)', 'Lead', [], with_path=True)
simple_page('MFG_Opportunity_RPDemo', 'MFG Opportunity (RPDemo)', 'Opportunity', ['Quotes', 'AttachedContentDocuments', 'AttachedContentNotes'], with_path=True)
simple_page('MFG_Quote_RPDemo', 'MFG Quote (RPDemo)', 'Quote', ['QuoteLineItems', 'QuoteDocuments'], with_activity=False)
simple_page('MFG_Product_RPDemo', 'MFG Product (RPDemo)', 'Product2', ['Customer_Products_RPDemo__r', 'PricebookEntries'], with_activity=False)
simple_page('MFG_Customer_Product_RPDemo', 'MFG Customer Product (RPDemo)', CP, ['Purchase_History_RPDemo__r', 'Opportunities_RPDemo__r'], with_activity=False)

# ---------- Home ----------
# The Home page is curated by hand in the org and captured into the repo. The generator never writes it;
# it only stays in the manifest so installs deploy the captured version.
add('FlexiPage', 'MFG_Home_RPDemo')

# ---------- App ----------
def ao(action, content, obj, ff):
    return f'''    <actionOverrides>
        <actionName>{action}</actionName>
        <content>{content}</content>
        <formFactor>{ff}</formFactor>
        <skipRecordTypeSelect>false</skipRecordTypeSelect>
        <type>Flexipage</type>
        <pageOrSobjectType>{obj}</pageOrSobjectType>
    </actionOverrides>'''
def pao(content, obj, rtn, ff):
    return f'''    <profileActionOverrides>
        <actionName>View</actionName>
        <content>{content}</content>
        <formFactor>{ff}</formFactor>
        <pageOrSobjectType>{obj}</pageOrSobjectType>
        <recordType>{rtn}</recordType>
        <type>Flexipage</type>
        <profile>Admin</profile>
    </profileActionOverrides>'''
acts = [ao('View', 'MFG_Customer_Product_RPDemo', CP, ff) for ff in ['Large', 'Small']] + [ao('Tab', 'MFG_Home_RPDemo', 'standard-home', 'Large')]
pages = {'Account.MFG_Customer_RPDemo': 'MFG_Account_RPDemo', 'Contact.MFG_Contact_RPDemo': 'MFG_Contact_RPDemo', 'Lead.MFG_Lead_RPDemo': 'MFG_Lead_RPDemo',
         'Opportunity.New_Product_RPDemo': 'MFG_Opportunity_RPDemo', 'Opportunity.Existing_Product_RPDemo': 'MFG_Opportunity_RPDemo',
         'Quote.MFG_Quote_RPDemo': 'MFG_Quote_RPDemo', 'Product2.MFG_Product_RPDemo': 'MFG_Product_RPDemo'}
paos = [pao(pg, k.split('.')[0], k, ff) for k, pg in pages.items() for ff in ['Large', 'Small']]
tabs = ['standard-home', 'standard-Lead', 'standard-Account', 'standard-Contact', 'standard-Opportunity', 'standard-Quote', 'standard-Product2', CP, 'standard-report', 'standard-Dashboard']
app = ('\n'.join(acts) + '''
    <description>MFG Chemical demo: customers across Chempax, Sage and NetSuite, pricing and margin per lb, new product feasibility.</description>
    <formFactors>Small</formFactors>
    <formFactors>Large</formFactors>
    <isNavAutoTempTabsDisabled>false</isNavAutoTempTabsDisabled>
    <isNavPersonalizationDisabled>false</isNavPersonalizationDisabled>
    <isNavTabPersistenceDisabled>false</isNavTabPersistenceDisabled>
    <isOmniPinnedViewEnabled>false</isOmniPinnedViewEnabled>
    <label>MFG Chemical</label>
    <navType>Standard</navType>
''' + '\n'.join(paos) + '\n' + '\n'.join(f'    <tabs>{t}</tabs>' for t in tabs) + '\n    <uiType>Lightning</uiType>')
write(f'{P}/applications/MFG_Chemical_RPDemo.app-meta.xml', wrap('CustomApplication', app))
add('CustomApplication', 'MFG_Chemical_RPDemo')

# ---------- Permission set ----------
fp = ''.join(f'''
    <fieldPermissions>
        <editable>{"true" if e else "false"}</editable>
        <field>{o}.{f}</field>
        <readable>true</readable>
    </fieldPermissions>''' for o, f, e in sorted(set(FIELDS)))
op = ''.join(f'''
    <objectPermissions>
        <allowCreate>true</allowCreate>
        <allowDelete>true</allowDelete>
        <allowEdit>true</allowEdit>
        <allowRead>true</allowRead>
        <modifyAllRecords>false</modifyAllRecords>
        <object>{o}</object>
        <viewAllRecords>false</viewAllRecords>
    </objectPermissions>''' for o in [CP, PH])
op = ''.join(f'''
    <objectPermissions>
        <allowCreate>false</allowCreate>
        <allowDelete>false</allowDelete>
        <allowEdit>false</allowEdit>
        <allowRead>true</allowRead>
        <modifyAllRecords>false</modifyAllRecords>
        <object>{o}</object>
        <viewAllRecords>false</viewAllRecords>
    </objectPermissions>''' for o in ['Account', 'Contact', 'Product2']) + op
rv = ''.join(f'''
    <recordTypeVisibilities>
        <recordType>{r}</recordType>
        <visible>true</visible>
    </recordTypeVisibilities>''' for r in OUR_RTS)
ps = f'''    <applicationVisibilities>
        <application>MFG_Chemical_RPDemo</application>
        <visible>true</visible>
    </applicationVisibilities>
    <description>Access to the MFG Chemical demo, its objects and fields, and the foundation key fields.</description>{fp}
    <hasActivationRequired>false</hasActivationRequired>
    <label>MFG Chemical Access (RPDemo)</label>{op}{rv}
    <tabSettings>
        <tab>{CP}</tab>
        <visibility>Visible</visibility>
    </tabSettings>'''
write(f'{P}/permissionsets/MFG_Chemical_Access_RPDemo.permissionset-meta.xml', wrap('PermissionSet', ps))
add('PermissionSet', 'MFG_Chemical_Access_RPDemo')

# ---------- Admin profile: layouts, our record types as defaults, SDO record types hidden ----------
def lenc(n): return n.replace('(', '%28').replace(')', '%29')
la = ''.join(f'''
    <layoutAssignments>
        <layout>{lenc(l)}</layout>{f"""
        <recordType>{k}</recordType>""" if '.' in k else ''}
    </layoutAssignments>''' for k, l in sorted(LAYOUTS.items()))
rtv = ''.join(f'''
    <recordTypeVisibilities>
        <default>{"false" if r == 'Opportunity.Existing_Product_RPDemo' else "true"}</default>
        <recordType>{r}</recordType>
        <visible>true</visible>
    </recordTypeVisibilities>''' for r in OUR_RTS)
rtv += ''.join(f'''
    <recordTypeVisibilities>
        <default>false</default>
        <recordType>{r}</recordType>
        <visible>false</visible>
    </recordTypeVisibilities>''' for r in SDO_RTS)
write(f'{P}/profiles/Admin.profile-meta.xml', wrap('Profile', la.lstrip('\n') + rtv))
add('Profile', 'Admin')
