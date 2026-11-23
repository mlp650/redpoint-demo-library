#!/usr/bin/env python3
"""Max Trans restorable: the RFP (opportunity) page as shown in the demo (archive/max-trans screens; Marc's screenshot
of "GLBS 2027 Dry Van & Flatbed RFP", Nov 20, 2026). Safe to rerun.

    python3 -I tools/demo-builder/max-trans-rfp-page/build.py

The Max Trans app opened RFPs on demo-org's own Opportunity_Record_Page, which the capture didn't include, so a
restore showed the SDO's busy opportunity page (commission breakdown, Close Plan, Quip). This adds Max_Trans_RFP_Page:
header (Amount, Close Date, Bid Due Date: the Max Trans RFP compact layout), the stage path, Details with one
"Opportunity Summary" section, Related, and Activity. Assigned in the Max Trans Sales app to the Max Trans record type.
"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from opportunity_page import opportunity_page

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
P = os.path.join(ROOT, 'archive', 'max-trans', 'restorable', 'package')
PAGE = 'Max_Trans_RFP_Page'

def rd(p): return open(p, encoding='utf-8').read()
def wr(p, t): open(p, 'w', encoding='utf-8', newline='\n').write(t)

wr(os.path.join(P, 'flexipages/%s.flexipage' % PAGE), opportunity_page(
    'Max Trans RFP Page', 'Max Trans RFP page as shown in the demo (rebuilt from screenshots).', None, None, None, None,
    read_only=('Days_Since_Proposal_Sent__c', 'Days_Until_Bid_Due__c'), related=None, files=False,
    sections=[('Opportunity Summary',
               ['Name', 'AccountId', 'Amount', 'Days_Since_Proposal_Sent__c', 'Proposal_Sent_Date__c', 'Days_Until_Bid_Due__c'],
               ['StageName', 'Probability', 'CloseDate', 'Bid_Due_Date__c', 'Description'])]))

p = os.path.join(P, 'applications/Max_Trans_Sales.app'); t = rd(p)
if '<content>%s</content>' % PAGE not in t:
    t = t.replace('    <profileActionOverrides>', '    <profileActionOverrides>\n        <actionName>View</actionName>\n        <content>%s</content>\n'
                  '        <formFactor>Large</formFactor>\n        <pageOrSobjectType>Opportunity</pageOrSobjectType>\n'
                  '        <recordType>Opportunity.Max_Trans_Opportunity_Record</recordType>\n        <type>Flexipage</type>\n'
                  '        <profile>Admin</profile>\n    </profileActionOverrides>\n    <profileActionOverrides>' % PAGE, 1)
wr(p, t)

p = os.path.join(P, 'package.xml'); t = rd(p)
if '<members>%s</members>' % PAGE not in t:
    t = t.replace('        <members>Max_Trans_Home</members>', '        <members>Max_Trans_Home</members>\n        <members>%s</members>' % PAGE, 1)
assert '<members>%s</members>' % PAGE in t
wr(p, t)
print('Max Trans: RFP page written and assigned')
