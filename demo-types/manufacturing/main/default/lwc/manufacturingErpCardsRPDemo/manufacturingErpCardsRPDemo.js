import { LightningElement, api, wire } from 'lwc';
import { getRecord } from 'lightning/uiRecordApi';

// One card per ERP. Values come from roll-ups on the Account, so this component only reads the record.
const SYSTEMS = [
    { api: 'ERP1', label: 'Epicor', division: 'Industrial', theme: 'erp1', pitch: 'Not buying from Industrial yet. Cross-sell opportunity.' },
    { api: 'ERP2', label: 'Sage', division: 'Performance Products', theme: 'erp2', pitch: 'Not buying from Performance Products yet. Cross-sell opportunity.' },
    { api: 'ERP3', label: 'NetSuite', division: 'Specialty', theme: 'erp3', pitch: 'Not buying from Specialty yet. Cross-sell opportunity.' }
];
const PER_SYSTEM = ['Customer_ID', 'Last_Order', 'Lbs_12_Mo', 'Lbs_Prior_12_Mo', 'Revenue_12_Mo', 'Price_per_Lb', 'Margin_per_Lb'];
const TOTALS = ['Last_Order_Date', 'Lbs_Last_12_Months', 'Lbs_Prior_12_Months', 'Revenue_Last_12_Months', 'Avg_Price_per_Lb', 'Avg_Margin_per_Lb'];
const FIELDS = [
    ...SYSTEMS.flatMap(s => PER_SYSTEM.map(f => `Account.${s.api}_${f}_RPDemo__c`)),
    ...TOTALS.map(f => `Account.${f}_RPDemo__c`)
];

const num = v => (v === null || v === undefined || v === '' ? null : Number(v));
const lbs = v => (num(v) === null ? '—' : `${Math.round(num(v)).toLocaleString('en-US')} lbs`);
const perLb = v => (num(v) === null ? '—' : `$${num(v).toFixed(2)}`);
function money(v) {
    const n = num(v);
    if (n === null) return '—';
    if (Math.abs(n) >= 1e6) return `$${(n / 1e6).toFixed(2)}M`;
    if (Math.abs(n) >= 1e3) return `$${(n / 1e3).toFixed(0)}K`;
    return `$${n.toFixed(0)}`;
}
function daysAgo(dateStr) {
    if (!dateStr) return '—';
    const d = new Date(`${dateStr}T12:00:00`);
    const days = Math.round((Date.now() - d.getTime()) / 86400000);
    if (days <= 0) return 'today';
    if (days === 1) return '1 day ago';
    if (days < 60) return `${days} days ago`;
    return `${Math.round(days / 30)} months ago`;
}
function trend(cur, prior) {
    const c = num(cur); const p = num(prior);
    if (!p) return { text: 'new this year', cls: 'badge' };
    const pct = Math.round(((c || 0) - p) / p * 100);
    return { text: `${pct >= 0 ? '▲' : '▼'} ${Math.abs(pct)}% vs prior 12 mo`, cls: pct >= 0 ? 'badge up' : 'badge down' };
}

export default class ManufacturingErpCardsRPDemo extends LightningElement {
    @api recordId;
    record;
    error;

    @wire(getRecord, { recordId: '$recordId', fields: FIELDS })
    wired({ data, error }) {
        if (data) { this.record = data; this.error = undefined; }
        if (error) { this.error = error; }
    }

    v(name) { return this.record?.fields?.[`${name}_RPDemo__c`]?.value; }

    get ready() { return !!this.record; }

    get cards() {
        return SYSTEMS.map(s => {
            const active = !!this.v(`${s.api}_Last_Order`);
            const t = trend(this.v(`${s.api}_Lbs_12_Mo`), this.v(`${s.api}_Lbs_Prior_12_Mo`));
            return {
                key: s.api,
                title: `${s.label} · ${s.division}`,
                active,
                cardClass: `card ${s.theme}${active ? '' : ' inactive'}`,
                customerId: this.v(`${s.api}_Customer_ID`) ? `Customer ID ${this.v(`${s.api}_Customer_ID`)}` : 'No customer record',
                lbs: lbs(this.v(`${s.api}_Lbs_12_Mo`)),
                prior: lbs(this.v(`${s.api}_Lbs_Prior_12_Mo`)),
                trendText: t.text,
                trendClass: t.cls,
                revenue: money(this.v(`${s.api}_Revenue_12_Mo`)),
                margin: perLb(this.v(`${s.api}_Margin_per_Lb`)),
                price: perLb(this.v(`${s.api}_Price_per_Lb`)),
                lastOrder: daysAgo(this.v(`${s.api}_Last_Order`)),
                pitch: s.pitch
            };
        });
    }

    get totals() {
        const t = trend(this.v('Lbs_Last_12_Months'), this.v('Lbs_Prior_12_Months'));
        return {
            lbs: lbs(this.v('Lbs_Last_12_Months')),
            prior: lbs(this.v('Lbs_Prior_12_Months')),
            trendText: t.text,
            trendClass: t.cls,
            revenue: money(this.v('Revenue_Last_12_Months')),
            price: perLb(this.v('Avg_Price_per_Lb')),
            margin: perLb(this.v('Avg_Margin_per_Lb')),
            lastOrder: daysAgo(this.v('Last_Order_Date'))
        };
    }
}