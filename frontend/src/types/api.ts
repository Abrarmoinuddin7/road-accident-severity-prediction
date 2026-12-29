/** TypeScript interfaces matching the FastAPI backend OpenAPI contract exactly. */

export type UserRole = 'user' | 'admin';

export interface ApiErrorDetail {
  field: string;
  issue: string;
}

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details: ApiErrorDetail[];
  };
}

export interface NormalizedApiError {
  status: number;
  code: string;
  message: string;
  details: ApiErrorDetail[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface MessageResponse {
  message: string;
}

export interface PilotBounds {
  min_latitude: number;
  max_latitude: number;
  min_longitude: number;
  max_longitude: number;
}

export interface PublicOverviewResponse {
  project_name: string;
  pilot_region: string;
  pilot_bounds: PilotBounds;
  severity_classes: string[];
  model_disclaimer: string;
  hospital_disclaimer: string;
  meta: {
    distance_method: string;
    live_bed_tracking: boolean;
  };
}

export interface UserResponse {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserResponse;
}

export interface HospitalResponse {
  id: string;
  hospital_slug: string;
  name: string;
  hospital_type: string | null;
  address: string | null;
  locality: string | null;
  city: string;
  state: string;
  pincode: string | null;
  latitude: number;
  longitude: number;
  phone: string | null;
  has_emergency_flag: boolean | null;
  has_trauma_flag: boolean | null;
  data_source: string;
  last_verified_date: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface PublicHospitalPreviewItem {
  id: string;
  hospital_slug: string;
  name: string;
  hospital_type: string | null;
  locality: string | null;
  latitude: number;
  longitude: number;
  has_emergency_flag: boolean | null;
  has_trauma_flag: boolean | null;
  last_verified_date: string | null;
}

export interface PublicHospitalPreviewResponse {
  items: PublicHospitalPreviewItem[];
  total_returned: number;
  pilot_bounds: PilotBounds;
  disclaimer: string;
}

export interface HospitalRecommendationItem {
  rank_order: number;
  hospital_id: string;
  hospital_slug: string;
  name: string;
  distance_km: number;
  distance_method: string;
  hospital_type: string | null;
  locality: string | null;
  address: string | null;
  phone: string | null;
  has_emergency_flag: boolean | null;
  has_trauma_flag: boolean | null;
  latitude: number;
  longitude: number;
  last_verified_date: string | null;
}

export interface HospitalRecommendRequest {
  latitude: number;
  longitude: number;
  max_radius_km: number;
  hospital_type: string | null;
  require_emergency_flag: boolean;
  require_trauma_flag: boolean;
  limit: number;
}

export interface HospitalRecommendResponse {
  latitude: number;
  longitude: number;
  within_pilot_bounds: boolean;
  bounds_warning: string | null;
  distance_method: string;
  recommendations: HospitalRecommendationItem[];
  disclaimer: string;
}

export interface FormFeatureOption {
  value: number;
  label: string;
}

export interface FormFeatureDefinition {
  name: string;
  label: string;
  type: 'integer' | 'categorical' | 'discrete_numeric';
  min?: number;
  max?: number;
  unit?: string;
  allowed_values?: number[];
  options?: FormFeatureOption[];
  derived_from?: string;
}

export interface FormSchemaResponse {
  schema_version: string;
  active_model_ready: boolean;
  active_model_run_id: string | null;
  target: string;
  severity_classes: string[];
  speed_unit: string;
  features: FormFeatureDefinition[];
  pilot_bounds: PilotBounds;
  model_disclaimer: string;
  hospital_disclaimer: string;
}

export interface CoreFeatureInput {
  month: number;
  is_weekend: 0 | 1;
  day_of_week: number;
  hour: number;
  weather_conditions: number;
  road_surface_conditions: number;
  road_type: number;
  junction_detail_historic: number;
  junction_control: number;
  light_conditions: number;
  speed_limit: number;
  urban_or_rural_area: number;
}

export interface PredictionCreateRequest {
  features: CoreFeatureInput;
  location: {
    latitude: number;
    longitude: number;
    location_label?: string | null;
  };
  hospital_filters: {
    max_radius_km: number;
    hospital_type: string | null;
    require_emergency_flag: boolean;
    require_trauma_flag: boolean;
    limit: number;
  };
}

export interface PredictionResponse {
  id: string;
  user_id: string;
  model_run_id: string;
  input_features: Record<string, unknown>;
  latitude: number;
  longitude: number;
  location_label: string | null;
  predicted_severity: string;
  class_probabilities: Record<string, number> | null;
  explanation_payload: Record<string, unknown> | null;
  explanation_summary: string | null;
  within_pilot_bounds: boolean;
  created_at: string;
  recommended_hospitals: HospitalRecommendationItem[];
}

export interface ReportResponse {
  id: string;
  user_id: string;
  report_type: string;
  format: 'pdf' | 'csv';
  prediction_id: string | null;
  filter_params: Record<string, unknown> | null;
  file_path: string | null;
  created_at: string;
}

export interface UserSummary {
  total_predictions: number;
  severity_counts: Record<string, number>;
  total_reports: number;
}

export interface AdminOverview {
  users_total: number;
  users_active: number;
  hospitals_active: number;
  datasets_total: number;
  model_runs_total: number;
  predictions_total: number;
  reports_total: number;
}

export interface DatasetResponse {
  id: string;
  name: string;
  description: string | null;
  source_region: string | null;
  original_filename: string;
  file_size_bytes: number;
  row_count: number | null;
  column_count: number | null;
  schema_summary: Record<string, unknown> | null;
  column_mapping: Record<string, unknown> | null;
  severity_mapping: Record<string, unknown> | null;
  status: string;
  is_active: boolean;
  uploaded_by: string | null;
  created_at: string;
}

export interface ModelRunResponse {
  id: string;
  dataset_id: string;
  training_batch_id: string;
  model_name: string;
  model_family: string;
  version_label: string;
  status: string;
  random_seed: number;
  hyperparameters: Record<string, unknown> | null;
  preprocessing_config: Record<string, unknown> | null;
  evaluation_metrics: Record<string, unknown> | null;
  confusion_matrix: Record<string, unknown> | null;
  global_feature_importance: Record<string, unknown> | null;
  training_duration_sec: number | null;
  artifact_path: string | null;
  preprocessor_path: string | null;
  is_active_model: boolean;
  error_message: string | null;
  trained_by: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface AuditLogResponse {
  id: string;
  actor_user_id: string | null;
  action_type: string;
  target_entity: string;
  target_id: string | null;
  details: Record<string, unknown> | null;
  created_at: string;
}
