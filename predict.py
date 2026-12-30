"""Feature preparation and scoring for the original trained CatBoost pipeline."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
MODEL_PATH = ROOT / 'models' / 'sales_effectiveness_model.joblib'
INPUT_COLUMNS = ['product_id','source','location','created','has_mobile','has_email']
FEATURES = ['product_id','source','location','created_month','created_day','created_dayofweek','created_hour','is_weekend','has_mobile','has_email']
CATEGORICAL = FEATURES[:3]
NUMERICAL = FEATURES[3:]
MAX_BATCH_ROWS = 20000
HISTORICAL_START = pd.Timestamp('2018-04-28')
HISTORICAL_END = pd.Timestamp('2018-11-14 23:59')


def load_artifact(path=MODEL_PATH):
    # Only load the bundled, trusted project artifact; never accept uploaded pickle files.
    artifact = joblib.load(path)
    required = {'model','model_name','threshold','selected_features','categorical_features','numerical_features','target_mapping'}
    if not isinstance(artifact, dict) or not required.issubset(artifact):
        raise ValueError('Invalid model artifact: required metadata is missing.')
    if (list(artifact['selected_features']) != FEATURES or list(artifact['categorical_features']) != CATEGORICAL
            or list(artifact['numerical_features']) != NUMERICAL):
        raise ValueError('The artifact feature schema does not match the app.')
    if sorted(artifact['model'].classes_.tolist()) != [0, 1] or not (0 < float(artifact['threshold']) < 1):
        raise ValueError('Unexpected binary classifier or threshold.')
    if artifact['target_mapping'] != {0: 'Low Potential', 1: 'High Potential'}:
        raise ValueError('Unexpected target label mapping.')
    return artifact


def category_options(artifact):
    encoder = (artifact['model'].named_steps['preprocessor']
               .named_transformers_['categorical'].named_steps['encoder'])
    return {key: list(values) for key, values in zip(CATEGORICAL, encoder.categories_)}


def _row_message(mask, text):
    indices = np.flatnonzero(np.asarray(mask, dtype=bool)) + 1
    shown = ', '.join(str(i) for i in indices[:8])
    remaining = f' (+{len(indices)-8} more)' if len(indices)>8 else ''
    return f'{text}: data row(s) {shown}{remaining}.'


def prepare_features(inputs, artifact):
    """Validate six entry fields and reproduce the notebook's ten-feature schema.

    Blank product / source / location values are handled by the fitted imputer.
    Timestamp must be local, minute-resolution (YYYY-MM-DD HH:MM). Contact
    indicators are required 0/1 values; raw contact details are never processed.
    """
    if not isinstance(inputs, pd.DataFrame) or inputs.empty:
        raise ValueError('Provide at least one lead.')
    if len(inputs) > MAX_BATCH_ROWS:
        raise ValueError(f'Upload at most {MAX_BATCH_ROWS:,} leads at a time.')
    if inputs.columns.duplicated().any():
        raise ValueError('Duplicate CSV column names are not allowed.')
    missing = [c for c in INPUT_COLUMNS if c not in inputs.columns]
    if missing:
        raise ValueError('Missing required columns: ' + ', '.join(missing))
    data = inputs[INPUT_COLUMNS].copy().reset_index(drop=True)
    opts = category_options(artifact)
    errors = []
    features = pd.DataFrame(index=data.index)
    for key in CATEGORICAL:
        raw = data[key].astype('string').str.strip()
        absent = raw.isna() | raw.eq('').fillna(False)
        if key == 'product_id':
            converted = pd.to_numeric(raw, errors='coerce')
            invalid = ~absent & ~converted.isin(opts[key])
            features[key] = converted.astype(float).astype(object).where(~absent, np.nan)
        else:
            invalid = ~absent & ~raw.isin(opts[key])
            features[key] = raw.astype(object).where(~absent, np.nan)
        if invalid.any():
            errors.append(_row_message(invalid, f'Invalid or unseen {key}; use a trained category or leave blank'))
    raw_date = data['created'].astype('string').str.strip()
    date = pd.to_datetime(raw_date, format='%Y-%m-%d %H:%M', errors='coerce')
    date_invalid = date.isna() | ~raw_date.str.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}', na=False)
    if date_invalid.any():
        errors.append(_row_message(date_invalid, 'Invalid created date; use YYYY-MM-DD HH:MM'))
    # Same engineered fields and Monday=0 weekday convention as the notebook.
    features['created_month'] = date.dt.month.astype(float)
    features['created_day'] = date.dt.day.astype(float)
    features['created_dayofweek'] = date.dt.dayofweek.astype(float)
    features['created_hour'] = date.dt.hour.astype(float)
    features['is_weekend'] = date.dt.dayofweek.isin([5,6]).astype(float)
    for key in ['has_mobile','has_email']:
        value = data[key].astype('string').str.strip()
        invalid = ~value.isin(['0','1'])
        if invalid.any():
            errors.append(_row_message(invalid, f'{key} must be 0 or 1'))
        features[key] = pd.to_numeric(value, errors='coerce').astype(float)
    if errors:
        raise ValueError('\n'.join(errors))
    warnings = pd.Series('', index=data.index, dtype=object)
    warnings.loc[(date < HISTORICAL_START) | (date > HISTORICAL_END)] = 'Outside historical data period'
    return features[FEATURES], warnings


def score_leads(inputs, artifact):
    features, warnings = prepare_features(inputs, artifact)
    model = artifact['model']
    idx = list(model.classes_).index(1)
    scores = np.asarray(model.predict_proba(features))[:, idx]
    if not np.all(np.isfinite(scores)) or not np.all((0 <= scores) & (scores <= 1)):
        raise RuntimeError('Model returned invalid scores.')
    threshold = float(artifact['threshold'])
    labels = np.where(scores >= threshold, artifact['target_mapping'][1], artifact['target_mapping'][0])
    # Preserve input order; return only predictions, safe row identifiers and warnings.
    return pd.DataFrame({'row_number': np.arange(1,len(features)+1),
                         'lead_score': scores, 'lead_score_pct': scores*100,
                         'prediction': labels, 'threshold': threshold,
                         'warning': warnings.to_numpy()})
