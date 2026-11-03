import { LightningElement, api, wire } from 'lwc';
import { getRecord, notifyRecordUpdateAvailable } from 'lightning/uiRecordApi';

const NAMES = ['Customer_Grade', 'Customer_Score', 'Grade_Reason', 'Buying_Trend_Points', 'Margin_Points', 'Recency_Points', 'Volume_Points',
    'Assessment_Points', 'Lbs_Last_12_Months', 'Lbs_Prior_12_Months', 'Active_Products', 'Products_Below_Target', 'Days_Since_Last_Order',
    'Relationship_Strength', 'Growth_Potential', 'Competitive_Pressure'];
const FIELDS = NAMES.map(n => `Account.${n}_RPDemo__c`);
const GRADE_CLASS = { A: 'letter a', B: 'letter b', C: 'letter c', D: 'letter d' };
const REP_POINTS = {
    Relationship_Strength: { Strong: 10, Steady: 6, 'At Risk': 0 },
    Growth_Potential: { High: 10, Medium: 5, Low: 0 },
    Competitive_Pressure: { Low: 10, Moderate: 5, High: 0 }
};

export default class MfgCustomerGradeRPDemo extends LightningElement {
    @api recordId;
    record;
    openData = [];
    openRep = [];
    saving = false;
    collapsed = false;

    get sectionClass() { return `slds-section${this.collapsed ? '' : ' slds-is-open'}`; }
    get expandedText() { return this.collapsed ? 'false' : 'true'; }
    toggleSection() { this.collapsed = !this.collapsed; }

    @wire(getRecord, { recordId: '$recordId', fields: FIELDS })
    wired({ data }) { if (data) this.record = data; }

    v(name) { return this.record?.fields?.[`${name}_RPDemo__c`]?.value; }
    n(name) { return Number(this.v(name) || 0); }
    get ready() { return !!this.record; }
    get grade() { return this.v('Customer_Grade') || '—'; }
    get gradeClass() { return GRADE_CLASS[this.v('Customer_Grade')] || 'letter'; }
    get score() { return `${this.n('Customer_Score')} of 100`; }
    get reason() { return this.v('Grade_Reason') || 'Nothing unusual to flag.'; }

    get dataTotal() {
        return this.n('Buying_Trend_Points') + this.n('Margin_Points') + this.n('Recency_Points') + this.n('Volume_Points');
    }
    get dataLabel() { return `From purchase history · ${this.dataTotal} of 70`; }
    get repLabel() { return `Rep assessment · ${this.n('Assessment_Points')} of 30`; }

    get trendText() {
        const cur = this.n('Lbs_Last_12_Months'); const prior = this.n('Lbs_Prior_12_Months');
        if (!prior) return 'new in the last year';
        const pct = Math.round((cur - prior) / prior * 100);
        return `${pct >= 0 ? '▲' : '▼'} ${Math.abs(pct)}% vs prior year`;
    }
    get marginText() {
        const active = this.n('Active_Products'); const below = this.n('Products_Below_Target');
        return active ? `${active - below} of ${active} products at target` : 'no purchases in the last year';
    }
    get lastOrderText() {
        const d = this.v('Days_Since_Last_Order');
        if (d === null || d === undefined) return 'no orders on record';
        return d <= 0 ? 'ordered today' : `${d} day${d === 1 ? '' : 's'} ago`;
    }
    get sizeText() { return `${Math.round(this.n('Lbs_Last_12_Months')).toLocaleString('en-US')} lbs in 12 months`; }

    get buyingLabel() { return `Buying trend · ${this.n('Buying_Trend_Points')} / 20 · ${this.trendText}`; }
    get marginLabel() { return `Margin vs target · ${this.n('Margin_Points')} / 20 · ${this.marginText}`; }
    get lastOrderLabel() { return `Last order · ${this.n('Recency_Points')} / 15 · ${this.lastOrderText}`; }
    get sizeLabel() { return `Account size · ${this.n('Volume_Points')} / 15 · ${this.sizeText}`; }
    repText(name) {
        const val = this.v(name);
        return val ? `${val} · ${REP_POINTS[name][val] ?? 0} / 10` : 'not set · 0 / 10';
    }
    get relationshipLabel() { return `Relationship strength · ${this.repText('Relationship_Strength')}`; }
    get growthLabel() { return `Growth potential · ${this.repText('Growth_Potential')}`; }
    get pressureLabel() { return `Competitive pressure · ${this.repText('Competitive_Pressure')}`; }

    handleDataToggle(e) { this.openData = e.detail.openSections; }
    handleRepToggle(e) { this.openRep = e.detail.openSections; }
    handleSubmit() { this.saving = true; }
    async handleSaved() {
        this.saving = false;
        // Formula fields recalculate on the server; ask the cache for the fresh grade.
        await notifyRecordUpdateAvailable([{ recordId: this.recordId }]);
    }
    handleError() { this.saving = false; }
}
