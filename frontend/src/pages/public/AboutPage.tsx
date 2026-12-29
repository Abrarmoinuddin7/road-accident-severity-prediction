import { InfoBanner } from '../../components/States';

export function AboutPage() {
  return (
    <div className="stack" style={{ gap: '1.25rem' }}>
      <div>
        <h1>About the Project &amp; Limitations</h1>
        <p className="page-subtitle">
          How predictions work, dataset provenance, and honest academic limitations.
        </p>
      </div>

      <InfoBanner variant="warning">
        <strong>Geographic Scope Notice:</strong> The severity prediction model is trained on{' '}
        <strong>Great Britain (UK DfT STATS19 2022, OGL v3.0)</strong> police-reported
        personal-injury collisions and is <strong>NOT validated for India or Hyderabad</strong>.
        Curated Hyderabad hospital mapping is a separate India-focused static feature.
      </InfoBanner>

      <div className="grid grid-2">
        <section className="card">
          <h2>How Prediction Works</h2>
          <ol style={{ paddingLeft: '1.25rem', margin: 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <li><strong>Schema-Driven Input:</strong> Authenticated users fill the 12 approved pre-event features loaded from <code>GET /api/v1/predictions/form-schema</code> (date-derived month/day/weekend, time-derived hour, weather, road surface, road type, junction detail &amp; control, lighting, speed limit in <strong>mph</strong>, urban/rural).</li>
            <li><strong>Leakage-Free Preprocessing:</strong> Train-only <code>ColumnTransformer</code> applies median imputation + scaling for numerics and explicit <code>Unknown</code> preservation + one-hot encoding for categoricals.</li>
            <li><strong>Multi-Model Comparison:</strong> Evaluated Dummy Baseline, Logistic Regression, Random Forest, HistGradientBoosting, and a CPU TensorFlow/Keras MLP on stratified 70/15/15 splits with balanced class weights.</li>
            <li><strong>Separate Hospital Lookup:</strong> Map coordinates picked for Hyderabad are <strong>never</strong> passed to the UK-trained model. They are used exclusively for Haversine straight-line distance ranking against curated hospitals.</li>
          </ol>
        </section>

        <section className="card">
          <h2>Dataset &amp; Model Limitations</h2>
          <ul style={{ paddingLeft: '1.25rem', margin: 0, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <li><strong>Modest Pre-Event Signal:</strong> Across Phase 4 evaluation on the untouched test set (<code>n=15,901</code>), Macro F1 ranged from <strong>0.3111</strong> (Keras MLP) to <strong>0.3489</strong> (Random Forest) with low Fatal precision (<code>0.036–0.045</code>). Road/weather factors alone cannot guarantee individual crash outcomes.</li>
            <li><strong>No Property-Damage-Only Class:</strong> STATS19 covers police-reported personal-injury collisions only (Fatal, Serious, Slight).</li>
            <li><strong>Static Hospital Metadata:</strong> Zero live bed, ICU, ventilator, blood-bank, or ambulance availability is tracked. Unverified ER/trauma services remain <code>NULL</code> (<code>Unknown</code>).</li>
            <li><strong>Straight-Line Distance:</strong> Haversine distance ignores traffic, one-way roads, flyovers, and water bodies.</li>
            <li><strong>Pilot Rectangle (`OD-08`):</strong> <code>lat 17.18–17.62</code>, <code>lng 78.22–78.68</code> defines the initial pilot boundary — not complete Hyderabad metropolitan or ORR coverage.</li>
          </ul>
        </section>
      </div>

      <section className="card">
        <h2>Attribution &amp; Emergency Notice</h2>
        <p className="text-muted" style={{ marginBottom: '0.4rem' }}>
          Contains public sector information licensed under the <strong>Open Government Licence v3.0</strong> (UK Department for Transport, STATS19 2022). Map tiles © OpenStreetMap contributors.
        </p>
        <p style={{ margin: 0 }}>
          <strong>In a real medical or road emergency, call 108 or 112 immediately.</strong> Do not rely on an academic prototype for emergency triage.
        </p>
      </section>
    </div>
  );
}
