"""LeadIQ — interactive sales lead prioritization and historical project dashboard."""
from datetime import date, time, datetime
import csv
import io
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st
from predict import load_artifact, category_options, score_leads, INPUT_COLUMNS, MAX_BATCH_ROWS, ROOT

st.set_page_config(page_title='LeadIQ | Sales Effectiveness', page_icon='📊', layout='wide')
TEAL, BLUE, ORANGE, INK = '#079A91', '#5476BA', '#D18C4D', '#14253A'
REPORTS = ROOT / 'reports'
SAMPLE = ROOT / 'examples' / 'sample_leads.csv'

# Premium light workspace with an ink-blue navigation and teal analytics palette.
# No remote fonts, external scripts, images, or additional dependencies.
st.markdown('''<style>
:root {--iq-ink:#14253a;--iq-navy:#101c30;--iq-teal:#079a91;--iq-text:#40536b;--iq-line:#dae4ee;--iq-paper:#fff;}
[data-testid="stAppViewContainer"] {background: #f3f6fa;}
[data-testid="stHeader"] {background:rgba(243,246,250,.92);}
.block-container {padding-top:2.35rem;padding-bottom:3rem;max-width:1380px;padding-left:2.4rem;padding-right:2.4rem;}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#101c30 0%,#182a40 100%);border-right:0;color:#e9eff6;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:1.2rem;}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] small,[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#c6d5e5 !important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {line-height:1.4;}
[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button {color:#d9e8f6;}
[data-testid="stSidebar"] hr {border-color:#34465d;margin:.9rem 0;}
.iq-brand {display:flex;align-items:center;gap:12px;margin:3px 0 17px;}
.iq-brand-symbol {display:grid;place-items:center;width:43px;height:43px;flex:0 0 43px;border-radius:12px;background:linear-gradient(135deg,#39d4bd,#0d8a9c);font-size:17px;font-weight:830;letter-spacing:-.055em;color:#0b2531;box-shadow:0 6px 24px #0a8a8d44;}
.iq-brand-name {font-size:26px;font-weight:800;line-height:1;letter-spacing:-.045em;color:#fff;}
.iq-brand-sub {font-size:11px;color:#a9bdd3;margin-top:5px;letter-spacing:.01em;}
.iq-nav-title {font-size:10px;text-transform:uppercase;letter-spacing:.14em;font-weight:700;color:#9eb1c7;margin:10px 0 1px;}
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {gap:6px;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:11px 12px;border-radius:9px;border:1px solid transparent;min-height:44px;transition:background .18s;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#253b50;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {background:#203e50;border-color:#335969;box-shadow:inset 3px 0 #43dbc3;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {color:#fff !important;font-weight:700;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:focus-within {outline:2px solid #4fd8c3;outline-offset:2px;}
.iq-side-card {margin:6px 0 14px;border:1px solid #34495e;background:#192d42;border-radius:11px;padding:15px;color:#e5edf5;}
.iq-side-label {font-size:10px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:#a2b9cf;}
.iq-side-model {display:flex;align-items:center;gap:8px;font-size:16px;font-weight:720;margin:7px 0;}
.iq-dot {width:8px;height:8px;border-radius:100%;background:#43dbc3;box-shadow:0 0 0 4px #43dbc326;}
.iq-side-detail {font-size:12px;color:#b6c9dc;line-height:1.6;}
.st-key-hero {background:linear-gradient(112deg,#14253b 0%,#173b50 74%,#165a62 100%);border:1px solid #23485d;border-radius:18px;padding:25px 28px 24px;box-shadow:0 8px 26px #1a365016;overflow:hidden;}
.st-key-hero h1 {color:#fff !important;font-size:clamp(1.65rem,2.7vw,2.45rem);font-weight:760;line-height:1.14;letter-spacing:-.045em;padding:0.1rem 0 0.15rem;}
.st-key-hero [data-testid="stCaptionContainer"] p {color:#c2d9e1 !important;font-size:.92rem;line-height:1.55;max-width:620px;margin:0;}
.iq-hero-detail {border-left:1px solid #b3e6df40;padding-left:16px;margin:4px 0;}
.iq-hero-label {font-size:10px;font-weight:700;letter-spacing:.10em;text-transform:uppercase;color:#a6d8d4;margin-bottom:5px;}
.iq-hero-value {font-size:18px;line-height:1.3;font-weight:700;color:#f0ffff;letter-spacing:-.025em;}
.iq-hero-desc {font-size:12px;color:#c4d8e1;margin-top:4px;}
h1,h2,h3 {letter-spacing:-.032em;color:var(--iq-ink);}
h2 {font-weight:720;font-size:1.44rem;}
h3 {font-weight:700;font-size:1.12rem;}
[data-testid="stMetric"] {background:#fff;border:1px solid var(--iq-line);border-radius:14px;padding:16px 18px;min-height:108px;box-shadow:0 3px 14px #213c5910;position:relative;overflow:hidden;}
[data-testid="stMetric"]:before {content:"";position:absolute;left:0;top:0;width:100%;height:3px;background:linear-gradient(90deg,#079a91,#84d5cb);}
[data-testid="stMetricLabel"] p {font-size:.8rem;font-weight:630;color:#576d82;letter-spacing:.01em;}
[data-testid="stMetricValue"] {color:var(--iq-ink);font-weight:780;font-size:clamp(1.25rem,2.4vw,1.95rem);font-variant-numeric:tabular-nums;letter-spacing:-.045em;}
[data-testid="stMetricDelta"] {font-size:.8rem;}
[data-testid="stVerticalBlockBorderWrapper"] {background:#fff;border-radius:14px;}
[data-testid="stForm"] {background:#fff;border:1px solid var(--iq-line);border-radius:15px;padding:20px 22px;box-shadow:0 3px 14px #213c5910;}
[data-testid="stForm"] [data-testid="stWidgetLabel"] p {color:#40536b;font-size:.85rem;font-weight:620;}
[data-baseweb="select"] > div,[data-testid="stDateInput"] input,[data-testid="stTimeInput"] input {border-radius:9px;}
[data-testid="stButton"] button,[data-testid="stFormSubmitButton"] button,[data-testid="stDownloadButton"] button {border-radius:9px;font-weight:660;min-height:42px;transition:box-shadow .18s,transform .18s;}
[data-testid="stButton"] button[kind="primary"],[data-testid="stFormSubmitButton"] button[kind="primary"],[data-testid="stDownloadButton"] button[kind="primary"] {background:#087e83;border-color:#087e83;color:white;box-shadow:0 4px 12px #087e8322;}
[data-testid="stButton"] button:hover,[data-testid="stFormSubmitButton"] button:hover,[data-testid="stDownloadButton"] button:hover {box-shadow:0 4px 13px #203c5520;}
[data-testid="stFileUploaderDropzone"] {background:#fff !important;border:1px dashed #9db6c9;border-radius:13px;padding:1.4rem;}
[data-testid="stExpander"] details {background:#fff;border:1px solid var(--iq-line);border-radius:11px;}
[data-testid="stDataFrame"] {border:1px solid var(--iq-line);border-radius:11px;overflow:hidden;}
[data-testid="stTabs"] [role="tablist"] {background:#e5edf3;padding:5px;gap:4px;border-radius:10px;border-bottom:0;}
[data-testid="stTabs"] [role="tab"] {padding:10px 16px;border-radius:7px;white-space:nowrap;color:#4b6177;font-weight:650;}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {background:#fff;color:#087e83;box-shadow:0 1px 5px #25455c14;}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {display:none;}
[data-testid="stAlert"] {border-radius:10px;}
.st-key-decision_panel {background:#fff;border-radius:15px;border:1px solid var(--iq-line);padding:21px 22px;box-shadow:0 3px 14px #213c5910;}
.st-key-decision_panel h3 {margin:0;}
.st-key-decision_panel [data-testid="stMetric"] {border:0;box-shadow:none;padding:3px 0;min-height:0;}
.st-key-decision_panel [data-testid="stMetric"]:before {display:none;}
.st-key-decision_panel [data-testid="stMetricValue"] {font-size:clamp(1.3rem,2vw,1.75rem);}
.iq-score-wrap {margin:5px 0 0;}
.iq-score-line {height:14px;border-radius:100px;background:#e7eef4;position:relative;overflow:visible;}
.iq-score-fill {position:absolute;top:0;left:0;height:14px;border-radius:100px;background:linear-gradient(90deg,#44bdba,#087e83);}
.iq-cutoff {position:absolute;top:-4px;height:22px;width:2px;background:#d29149;border-radius:2px;}
.iq-score-label {display:flex;justify-content:space-between;color:#64788c;font-size:11px;padding-top:7px;}
.iq-threshold-note {font-size:12px;color:#52677b;margin:5px 0 0;}
.iq-empty {border:1px dashed #cedde7;background:#f7fafc;border-radius:11px;padding:25px 18px;margin:2px 0;color:#4f667b;text-align:left;}
.iq-empty-title {font-size:17px;color:#17384b;font-weight:720;line-height:1.4;margin-bottom:7px;}
.iq-empty p {font-size:13px;line-height:1.6;margin:0;}
.iq-tag {display:inline-flex;align-items:center;gap:8px;border-radius:100px;padding:6px 11px;font-size:12px;font-weight:680;}
.iq-tag-high {background:#e3f5ec;color:#187853;}.iq-tag-low {background:#f0f3f7;color:#4a5f75;}
.iq-tag-dot {width:7px;height:7px;background:currentColor;border-radius:100%;}
[data-testid="stVegaLiteChart"] {background:#fff;border:1px solid var(--iq-line);border-radius:12px;padding:10px 10px 4px;}
@media(max-width:760px){.block-container {padding:1.6rem 1rem 2rem;}.st-key-hero {padding:19px;}.iq-hero-detail {border-left:0;border-top:1px solid #b3e6df40;padding-left:0;padding-top:10px;}.st-key-decision_panel{padding:16px;}}
</style>''', unsafe_allow_html=True)


def hero(title, subtitle, label, value, note):
    with st.container(key='hero'):
        left, right = st.columns([3,1], vertical_alignment='center')
        with left:
            st.title(title)
            st.caption(subtitle)
        with right:
            st.markdown(f'<div class="iq-hero-detail"><div class="iq-hero-label">{label}</div><div class="iq-hero-value">{value}</div><div class="iq-hero-desc">{note}</div></div>', unsafe_allow_html=True)


def render_chart(chart, **kwargs):
    chart = (chart.configure(background='white', font='sans-serif', padding=10)
             .configure_view(stroke=None)
             .configure_axis(labelColor='#52677B', titleColor='#40536B', labelFontSize=11,
                             titleFontSize=12, gridColor='#E8EFF4', domainColor='#C7D5E1',
                             tickColor='#C7D5E1', titlePadding=10, labelPadding=6)
             .configure_legend(labelColor='#40536B', titleColor='#40536B', labelFontSize=11,
                               orient='top', symbolLimit=10)
             .configure_title(color='#14253A', anchor='start', fontSize=15, fontWeight=700))
    st.altair_chart(chart, theme=None, **kwargs)


@st.cache_resource(show_spinner='Loading the trained CatBoost model…')
def get_model():
    return load_artifact()

@st.cache_data
def read_report(name):
    return pd.read_csv(REPORTS / name)


def pct(x):
    return f'{100*float(x):.2f}%'


def chart_bar(df, category, metric, title_x, color=TEAL, percentage=False):
    return (alt.Chart(df).mark_bar(color=color, cornerRadiusEnd=4)
            .encode(y=alt.Y(f'{category}:N', sort='-x', title=None, axis=alt.Axis(labelLimit=215)),
                    x=alt.X(f'{metric}:Q', title=title_x, scale=alt.Scale(zero=True)),
                    tooltip=[alt.Tooltip(f'{category}:N', title=category.replace('_',' ').title()),
                             alt.Tooltip(f'{metric}:Q', title=title_x, format='.4f' if 'Average Precision' in title_x else ('.2f' if percentage else ',.0f'))])
            .properties(height=max(170, 32*len(df)+28)))


with st.sidebar:
    st.markdown('''<div class="iq-brand"><div class="iq-brand-symbol">LQ</div><div><div class="iq-brand-name">LeadIQ</div><div class="iq-brand-sub">Sales Effectiveness</div></div></div>''', unsafe_allow_html=True)
    st.markdown('<div class="iq-nav-title">Workspace</div>', unsafe_allow_html=True)
    page = st.radio('Navigate', ['Lead prediction','Batch prediction','Sales dashboard','Model performance','About project'], label_visibility='collapsed')
    st.divider()
    st.markdown('''<div class="iq-side-card"><div class="iq-side-label">Decision model</div><div class="iq-side-model"><span class="iq-dot"></span>CatBoost</div><div class="iq-side-detail">Threshold 0.30 · Historical model<br>PRCL-0019</div></div>''', unsafe_allow_html=True)
    st.caption('Developed by Vijayaraja Selvam')
    st.caption('DataMites · Sales & Marketing Analytics')

try:
    artifact = get_model()
except Exception as exc:
    st.error('The bundled model could not be loaded. Run this app in the compatible environment from requirements.txt and check the models folder.')
    st.code(f'{type(exc).__name__}: {exc}')
    st.stop()
threshold = float(artifact['threshold'])
options = category_options(artifact)

if page == 'Lead prediction':
    hero('Lead prediction', 'Prioritize a sales lead using the trained model and its validated decision threshold.', 'Historical test', '1,339 leads', 'Chronological holdout')
    a,b,c = st.columns(3)
    a.metric('Model', artifact['model_name'])
    b.metric('Decision threshold', f'{threshold:.2f}')
    c.metric('Historical test recall', '83.55%')
    details, outcome = st.columns([1.6,1], gap='large', vertical_alignment='top')
    def label_product(v): return 'Unknown / missing' if v is None else f'Product {int(v)}'
    def label_cat(v): return 'Unknown / missing' if v is None else str(v)
    def index_for(lst, val): return lst.index(val) if val in lst else 0
    products = list(options['product_id']) + [None]
    sources = list(options['source']) + [None]
    locations = list(options['location']) + [None]
    with details:
        st.markdown('### Lead details')
        st.caption('Enter product, acquisition channel, location, creation time and contact availability.')
        with st.form('single_lead'):
            left,right = st.columns([1,1])
            with left:
                product = st.selectbox('Product ID', products, index=index_for(products,20.0), format_func=label_product)
                source = st.selectbox('Lead source', sources, index=index_for(sources,'Existing Client'), format_func=label_cat)
                location = st.selectbox('Location', locations, index=index_for(locations,'Bangalore'), format_func=label_cat)
            with right:
                created_date = st.date_input('Lead creation date', value=date(2018,10,15), min_value=date(2000,1,1), max_value=date(2100,12,31))
                created_time = st.time_input('Lead creation time', value=time(10,30))
                st.caption('Contact availability')
                mobile = st.checkbox('Mobile available', value=True)
                email = st.checkbox('Email available', value=True)
            submit = st.form_submit_button('Predict lead potential', type='primary', width='stretch')
        st.caption('The initial values are a synthetic historical example. No phone numbers or email addresses are required.')
    if submit:
        entry = pd.DataFrame([{'product_id': product, 'source': source, 'location': location,
                               'created': datetime.combine(created_date,created_time).strftime('%Y-%m-%d %H:%M'),
                               'has_mobile': int(mobile),'has_email': int(email)}])
        try:
            result = score_leads(entry,artifact).iloc[0]
            st.session_state['single_result'] = result.to_dict()
        except (ValueError,RuntimeError) as exc:
            st.session_state.pop('single_result',None)
            st.error(str(exc))
    with outcome:
        st.markdown('### Lead decision')
        st.caption('Model output · review before taking action')
        with st.container(key='decision_panel'):
            if 'single_result' in st.session_state:
                r = st.session_state['single_result']
                score = float(r['lead_score'])
                high = r['prediction']=='High Potential'
                st.markdown(f'<div class="iq-tag {"iq-tag-high" if high else "iq-tag-low"}"><span class="iq-tag-dot"></span>{"Prioritize for review" if high else "Lower priority"}</div>', unsafe_allow_html=True)
                st.metric('Lead potential score', f'{score:.2%}')
                st.markdown(f'<div class="iq-score-wrap"><div class="iq-score-line" role="img" aria-label="Lead score {score:.1%}. Decision threshold {threshold:.0%}."><div class="iq-score-fill" style="width:{score*100:.4f}%"></div><div class="iq-cutoff" style="left:{threshold*100:.4f}%"></div></div><div class="iq-score-label"><span>0%</span><span>100%</span></div><div class="iq-threshold-note">Gold marker: decision threshold {threshold:.0%}</div></div>', unsafe_allow_html=True)
                st.metric('Predicted category', r['prediction'])
                if high:
                    st.success('Prioritize for human review and timely follow-up, subject to sales capacity.')
                else:
                    st.info('Lower priority under this threshold. Review other CRM context; do not automatically reject.')
                if r['warning']:
                    st.warning('The creation date is outside the historical training / evaluation period. Model performance on new leads is unverified.')
                st.caption('Uncalibrated lead-category score, not a probability of purchase.')
            else:
                st.markdown('''<div class="iq-empty"><div class="iq-empty-title">Ready to score a lead</div><p>Complete the lead details and select <strong>Predict lead potential</strong>. The score, decision threshold, and recommended follow-up will appear here.</p></div>''', unsafe_allow_html=True)
                st.caption('The 0.30 decision threshold was selected on historical validation data.')
    st.divider()
    st.caption('Historical model from 2018. Validate on current leads before operational use.')

elif page == 'Batch prediction':
    hero('Batch prediction', 'Score a CSV of leads and download prioritized results in the original row order.', 'Batch capacity', '20,000 leads', 'CSV input · downloadable scores')
    st.markdown('### Choose your lead data')
    st.download_button('Download synthetic sample CSV', SAMPLE.read_bytes(), file_name='sample_leads.csv', mime='text/csv', on_click='ignore')
    with st.expander('Required CSV columns and validation', expanded=False):
        st.dataframe(pd.DataFrame({'Column': INPUT_COLUMNS,
                                   'Format': ['Trained product ID or blank','Trained source or blank','Trained location or blank','YYYY-MM-DD HH:MM (local time)','0 or 1','0 or 1']}), hide_index=True, width='stretch')
        st.caption('Unknown categories should be corrected or left blank for the fitted imputer. No raw contact details are needed. Maximum 20,000 rows. Only prediction results and row numbers are exported.')
        st.write('**Valid product IDs:**', ', '.join(str(int(v)) for v in options['product_id']))
        st.write('**Valid sources:**', ', '.join(options['source']))
        st.write('**Valid locations:**', ', '.join(options['location']))
    def clear_batch(): st.session_state.pop('batch_result', None)
    mode = st.radio('Data source', ['Synthetic example','Upload CSV'], horizontal=True, on_change=clear_batch)
    uploaded = None
    if mode=='Upload CSV':
        uploaded = st.file_uploader('Upload lead CSV', type=['csv'], on_change=clear_batch)
    else:
        st.dataframe(pd.read_csv(SAMPLE), hide_index=True, width='stretch', height=265)
    run = st.button('Generate batch predictions', type='primary', disabled=(mode=='Upload CSV' and uploaded is None))
    if run:
        try:
            file_bytes = SAMPLE.read_bytes() if mode=='Synthetic example' else uploaded.getvalue()
            decoded = file_bytes.decode('utf-8-sig')
            header = next(csv.reader(io.StringIO(decoded)), [])
            if len(header)!=len(set(header)):
                raise ValueError('CSV contains duplicate column headers.')
            data = pd.read_csv(io.StringIO(decoded), dtype=str, keep_default_na=False, nrows=MAX_BATCH_ROWS+1)
            result = score_leads(data,artifact)
            st.session_state['batch_result'] = result
        except (ValueError,RuntimeError,UnicodeError,pd.errors.ParserError) as exc:
            clear_batch()
            st.error(str(exc))
    if 'batch_result' in st.session_state:
        result = st.session_state['batch_result']
        st.markdown('### Batch results')
        high = int(result['prediction'].eq('High Potential').sum())
        c1,c2,c3,c4=st.columns(4)
        c1.metric('Scored leads',f'{len(result):,}')
        c2.metric('High Potential',f'{high:,}')
        c3.metric('Low Potential',f'{len(result)-high:,}')
        c4.metric('High Potential share',pct(high/len(result)))
        if (result['warning']!='').any():
            st.warning(f"{int(result['warning'].ne('').sum()):,} row(s) are outside the historical period; treat scores as unverified.")
        selection=st.selectbox('Show predictions',['All leads','High Potential','Low Potential'])
        shown=result if selection=='All leads' else result[result['prediction'].eq(selection)]
        st.dataframe(shown,hide_index=True,width='stretch',column_config={'lead_score':st.column_config.NumberColumn('Lead score',format='%.4f'), 'lead_score_pct':st.column_config.NumberColumn('Score (%)',format='%.2f%%'), 'row_number':'Data row','threshold':st.column_config.NumberColumn('Threshold',format='%.2f')})
        st.download_button('Download all predictions (CSV)',result.to_csv(index=False).encode('utf-8'),file_name='lead_predictions.csv',mime='text/csv',on_click='ignore',type='primary')
        st.caption('Results are held in this app session; customer data is not intentionally saved by the app. Use only permitted data.')

elif page == 'Sales dashboard':
    hero('Sales dashboard', 'Explore historic sales volume, lead quality and observed conversion by segment.', 'Data period', 'Apr–Nov 2018', 'Executed notebook aggregates')
    sources=read_report('historical_source.csv')
    total=int(sources.total_leads.sum()); classified=int(sources.classified_leads.sum()); high=int(sources.high_potential.sum()); converted=int(sources.converted_leads.sum())
    a,b,c,d=st.columns(4)
    a.metric('Total cleaned leads',f'{total:,}')
    b.metric('High Potential',f'{high:,}',help='Among classified leads only')
    c.metric('High Potential rate',pct(high/classified))
    d.metric('Observed conversion',pct(converted/total))
    st.caption(f'{classified:,} labelled leads · {total-classified:,} unresolved leads · {converted:,} records marked Converted')
    with st.container(border=True):
        st.markdown('**Lead category mix**')
        distribution = pd.DataFrame({'Category':['High Potential','Low Potential','Unresolved'], 'Leads':[high,classified-high,total-classified], 'Order':[0,1,2]})
        mix = alt.Chart(distribution).mark_bar(size=26, cornerRadiusEnd=3).encode(x=alt.X('Leads:Q',stack='zero',title=None,axis=None),color=alt.Color('Category:N',scale=alt.Scale(domain=['High Potential','Low Potential','Unresolved'],range=[TEAL,BLUE,'#A8B6C4']),legend=alt.Legend(title=None,orient='top')),order='Order:Q',tooltip=['Category',alt.Tooltip('Leads:Q',format=',')]).properties(height=35)
        render_chart(mix,width='stretch')
        st.caption(f'{high:,} high potential · {classified-high:,} low potential · {total-classified:,} unresolved (all {total:,} cleaned leads)')
    st.markdown('### Monthly trends')
    monthly=read_report('historical_monthly.csv')
    l,r=st.columns(2)
    for pane,metric,label,color in [(l,'total_leads','Total leads',BLUE),(r,'high_potential_rate','High Potential rate (%)',TEAL)]:
        with pane:
            base=alt.Chart(monthly).encode(x=alt.X('created:N', title='Month', sort='ascending',axis=alt.Axis(labelAngle=-25)),y=alt.Y(f'{metric}:Q',title=label,scale=alt.Scale(zero=True)),tooltip=['created',alt.Tooltip(f'{metric}:Q',title=label)])
            render_chart(base.mark_line(point=True,color=color).properties(height=240),width="stretch")
    st.caption('April and November are partial months. Counts are historical observations, not forecasts.')
    st.divider()
    st.markdown('### Segment performance')
    segment=st.selectbox('Break down by',['Lead source','Product','Location'])
    file,cat={'Lead source':('source','source'),'Product':('product','product_id'),'Location':('location','location')}[segment]
    table=read_report(f'historical_{file}.csv'); table[cat]=table[cat].astype(str)
    rates=table[(table.total_leads>=30)&(table.classified_leads>=30)&(table[cat]!='Unknown')]
    cols=st.columns(2)
    with cols[0]:
        st.subheader('Lead volume')
        render_chart(chart_bar(table.nlargest(10,'total_leads'),cat,'total_leads','Total leads',BLUE),width="stretch")
    with cols[1]:
        metric=st.radio('Performance rate',['High Potential rate','Observed conversion rate'],horizontal=True)
        m='high_potential_rate' if metric=='High Potential rate' else 'conversion_rate'
        render_chart(chart_bar(rates.nlargest(10,m),cat,m,metric+' (%)',TEAL,True),width="stretch")
    st.caption('Rate comparison uses categories with at least 30 total and classified leads, excluding Unknown. High Potential rate uses labelled leads; conversion uses all leads.')
    with st.expander('View historical segment table'):
        st.dataframe(table,hide_index=True,width='stretch')
    st.divider()
    st.markdown('### Business findings')
    a,b,c=st.columns(3)
    a.metric('Highest lead volume','Call', '2,547 leads',delta_color='off')
    b.metric('Existing Client conversion','68.63%', '51 leads',delta_color='off')
    c.metric('Product 20 conversion','32.35%', '102 leads',delta_color='off')
    st.caption('Highest observed rates among eligible segments. Historical associations do not establish causation or marketing ROI.')

elif page == 'Model performance':
    hero('Model performance', 'Inspect validation, held-out evaluation and the trade-offs behind the selected threshold.', 'Held-out test', '1,339 leads', 'Chronological evaluation')
    final=read_report('final_model_evaluation.csv').rename(columns={'Unnamed: 0':'Decision rule'})
    optimal=final.iloc[1]; default=final.iloc[0]
    a,b,c,d=st.columns(4)
    a.metric('Test accuracy',pct(optimal.Accuracy))
    b.metric('Recall · High Potential',pct(optimal.Recall),f"{(optimal.Recall-default.Recall)*100:+.2f} pp")
    c.metric('ROC-AUC',f"{optimal['ROC-AUC']:.4f}")
    d.metric('Average Precision',f"{optimal['Average Precision']:.4f}")
    st.markdown('### Evaluation detail')
    tabs=st.tabs(['Final evaluation','Model comparison','Threshold optimization','Feature importance'])
    with tabs[0]:
        st.subheader('Held-out test performance')
        st.caption('1,339 later records · 608 actual High Potential leads')
        st.dataframe(final,hide_index=True,width='stretch',column_config={k:st.column_config.NumberColumn(k,format='%.4f') for k in final.columns if k!='Decision rule'})
        vals=[('Default threshold (0.50)',[[665,66],[355,253]]),('Optimized threshold (0.30)',[[390,341],[100,508]])]
        c1,c2=st.columns(2)
        for box,(label,cm) in zip((c1,c2),vals):
            with box:
                st.markdown(f'**{label}**')
                df=pd.DataFrame([{'Actual':actual,'Predicted':pred,'Count':cm[ai][pi]} for ai,actual in enumerate(['Low Potential','High Potential']) for pi,pred in enumerate(['Low Potential','High Potential'])])
                base=alt.Chart(df).encode(x=alt.X('Predicted:N',sort=['Low Potential','High Potential'],title='Predicted'),y=alt.Y('Actual:N',sort=['Low Potential','High Potential'],title='Actual'),tooltip=['Actual','Predicted','Count'])
                heat=base.mark_rect(stroke='white',strokeWidth=2).encode(color=alt.Color('Count:Q',scale=alt.Scale(scheme='tealblues',domain=[0,665]),legend=None))
                txt=base.mark_text(fontSize=22,fontWeight='bold').encode(text='Count:Q',color=alt.condition('datum.Count > 330',alt.value('white'),alt.value(INK)))
                render_chart((heat+txt).properties(height=240),width="stretch")
        st.info('At 0.30, the model identifies 255 additional High Potential leads, with 275 extra false positives. This improves recall but increases follow-up workload.')
        st.caption('Confusion counts come from the executed notebook. ROC-AUC and Average Precision do not change with the decision threshold.')
    with tabs[1]:
        st.subheader('Six baseline models — 5-fold chronological CV')
        baseline=read_report('baseline_model_comparison.csv')
        render_chart(chart_bar(baseline,'Model','PR-AUC','Mean validation Average Precision',BLUE,True),width="stretch")
        st.dataframe(baseline.round(4),hide_index=True,width='stretch')
        st.subheader('Three tuned candidates')
        tuning=read_report('hyperparameter_tuning.csv'); long=tuning.melt(id_vars='Model',value_vars=['Baseline PR-AUC','Tuned PR-AUC'],var_name='Stage',value_name='AP')
        plot=alt.Chart(long).mark_bar(cornerRadiusEnd=3).encode(x=alt.X('AP:Q',title='Mean validation Average Precision',scale=alt.Scale(zero=True)),y=alt.Y('Model:N',sort=['CatBoost','Logistic Regression','XGBoost'],title=None),yOffset='Stage:N',color=alt.Color('Stage:N',scale=alt.Scale(domain=['Baseline PR-AUC','Tuned PR-AUC'],range=[BLUE,TEAL])),tooltip=['Model','Stage',alt.Tooltip('AP:Q',format='.4f')]).properties(height=230)
        render_chart(plot,width="stretch")
        st.dataframe(tuning.round(4),hide_index=True,width='stretch')
        st.caption('CatBoost leads tuned validation AP (0.6423), narrowly ahead of Logistic Regression (0.6415). This small difference is not evidence of significant superiority.')
    with tabs[2]:
        st.subheader('Validation operating-point selection')
        sweep=read_report('threshold_optimization.csv')
        long=sweep.melt(id_vars='Threshold',value_vars=['Precision','Recall','F1 Score','Accuracy'],var_name='Metric',value_name='Score')
        base=alt.Chart(long).mark_line(strokeWidth=2.3).encode(x=alt.X('Threshold:Q',scale=alt.Scale(domain=[0,1])),y=alt.Y('Score:Q',scale=alt.Scale(domain=[0,1])),color='Metric:N',tooltip=[alt.Tooltip('Threshold:Q',format='.2f'),'Metric',alt.Tooltip('Score:Q',format='.4f')])
        rule=alt.Chart(pd.DataFrame({'Threshold':[threshold]})).mark_rule(color=ORANGE,strokeDash=[5,4],strokeWidth=2).encode(x='Threshold:Q')
        render_chart((base+rule).properties(height=320),width="stretch")
        selected=float(st.slider('Inspect validation threshold (does not alter app predictions)',min_value=.05,max_value=.95,value=threshold,step=.01,format='%.2f'))
        row=sweep.iloc[(sweep.Threshold-selected).abs().argmin()]
        p,q,r,s=st.columns(4)
        for pane,key in zip((p,q,r,s),['Accuracy','Precision','Recall','F1 Score']): pane.metric(key,pct(row[key]))
        st.caption('Threshold 0.30 maximized validation F1 in the original notebook. The same folds were also used for tuning, so validation performance can be optimistic.')
    with tabs[3]:
        st.subheader('Permutation feature importance')
        fi=read_report('feature_importance.csv')
        chart=alt.Chart(fi).mark_bar(cornerRadiusEnd=3).encode(y=alt.Y('Feature:N',sort='-x',title=None),x=alt.X('Importance:Q',title='Mean decrease in Average Precision'),color=alt.condition('datum.Importance >= 0',alt.value(TEAL),alt.value(ORANGE)),tooltip=['Feature',alt.Tooltip('Importance:Q',format='.4f'),alt.Tooltip('Standard Deviation:Q',format='.4f')]).properties(height=340)
        render_chart(chart,width="stretch")
        st.dataframe(fi.round(4),hide_index=True,width='stretch')
        st.caption('Location, source and product ID were most influential in the historical test set. Importance is association, not causation.')

else:
    hero('About project', 'FicZon Sales Effectiveness Prediction · supervised binary classification.', 'Project reference', 'PRCL-0019', 'Vijayaraja Selvam · DataMites')
    st.subheader('Business objective')
    st.write('Support sales teams by identifying leads that match a historical proxy for High Potential, so promising contacts can be reviewed and followed up efficiently.')
    st.subheader('Methodology')
    st.markdown('1. Extracted 7,422 records from MySQL; removed 2 exact duplicates.\n2. Standardized and cleaned data, engineered calendar and contact-availability features.\n3. Mapped observed statuses to binary lead categories; preserved 726 uncertain Open / Long Term leads separately.\n4. Evaluated six classifiers on 5-fold chronological CV; tuned the top three and selected CatBoost.\n5. Selected a 0.30 F1-maximizing threshold using validation predictions; evaluated on 1,339 later records.\n6. Serialized the fitted preprocessing pipeline and classifier; explainability used permutation importance.')
    st.subheader('Limitations and responsible use')
    st.markdown('- Historical data from 2018; recent-data prospective validation is required.\n- High Potential is a target derived from statuses, not a confirmed purchase outcome.\n- The label share shifted from 29.79% in training to 45.41% in testing.\n- Confirm every feature was known at lead receipt; exact field update times were unavailable.\n- Model scores are not calibrated, and the optimized threshold increases false positives.\n- Location effects must be evaluated responsibly; avoid using the score as an automatic rejection rule.\n- Exclusion of unresolved leads limits generalization. CatBoost is a pilot candidate, with Logistic Regression a close alternative.')
    st.subheader('Data and model provenance')
    st.write('The app uses the original user-supplied CatBoost artifact, five uploaded performance CSVs, and four historical aggregate tables from the executed notebook. No raw customer dataset or MySQL credentials are bundled. The included sample leads are synthetic.')
    st.info('Keep the trained artifact and historical reports private unless the data owner authorizes publication. A public demo should use only data and artifacts approved for sharing.')
