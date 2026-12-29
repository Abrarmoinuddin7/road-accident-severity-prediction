import axios, { AxiosError } from 'axios';
import type {
  AdminOverview,
  ApiErrorEnvelope,
  AuditLogResponse,
  DatasetResponse,
  FormSchemaResponse,
  HospitalRecommendRequest,
  HospitalRecommendResponse,
  HospitalResponse,
  MessageResponse,
  ModelRunResponse,
  NormalizedApiError,
  PaginatedResponse,
  PredictionCreateRequest,
  PredictionResponse,
  PublicHospitalPreviewResponse,
  PublicOverviewResponse,
  ReportResponse,
  TokenResponse,
  UserResponse,
  UserSummary,
} from '../types/api';

const TOKEN_STORAGE_KEY = 'rasp_access_token';

const baseURL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, '') ||
  'http://localhost:8000/api/v1';

let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(fn: (() => void) | null): void {
  unauthorizedHandler = fn;
}

export function getStoredToken(): string | null {
  try {
    return window.sessionStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) {
      window.sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      window.sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage quota / privacy-mode errors safely.
  }
}

export const apiClient = axios.create({
  baseURL,
  timeout: 20000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function normalizeApiError(error: unknown): NormalizedApiError {
  if (axios.isAxiosError(error)) {
    const axErr = error as AxiosError<ApiErrorEnvelope>;
    const status = axErr.response?.status ?? 0;
    const envelope = axErr.response?.data?.error;
    if (envelope) {
      return {
        status,
        code: envelope.code || 'API_ERROR',
        message: envelope.message || 'Request failed.',
        details: Array.isArray(envelope.details) ? envelope.details : [],
      };
    }
    if (status === 0) {
      return {
        status: 0,
        code: 'NETWORK_ERROR',
        message: 'Cannot reach the backend API. Ensure FastAPI is running and CORS allows this origin.',
        details: [],
      };
    }
    return {
      status,
      code: 'HTTP_ERROR',
      message: axErr.message || 'Unexpected HTTP error.',
      details: [],
    };
  }
  return {
    status: 0,
    code: 'UNKNOWN_ERROR',
    message: 'An unexpected error occurred.',
    details: [],
  };
}

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      const reqUrl = String(error.config?.url ?? '');
      // Do not clear session on explicit wrong-password login/change-password attempts
      if (!reqUrl.includes('/auth/login') && !reqUrl.includes('/auth/change-password')) {
        setStoredToken(null);
        unauthorizedHandler?.();
      }
    }
    return Promise.reject(normalizeApiError(error));
  },
);

export const publicApi = {
  getOverview: async (): Promise<PublicOverviewResponse> =>
    (await apiClient.get<PublicOverviewResponse>('/public/overview')).data,
  getHospitalsPreview: async (limit = 10): Promise<PublicHospitalPreviewResponse> =>
    (await apiClient.get<PublicHospitalPreviewResponse>('/public/hospitals/preview', { params: { limit } })).data,
};

export const authApi = {
  register: async (payload: { full_name: string; email: string; password: string }): Promise<TokenResponse> =>
    (await apiClient.post<TokenResponse>('/auth/register', payload)).data,
  login: async (payload: { email: string; password: string }): Promise<TokenResponse> =>
    (await apiClient.post<TokenResponse>('/auth/login', payload)).data,
  logout: async (): Promise<MessageResponse> =>
    (await apiClient.post<MessageResponse>('/auth/logout')).data,
  me: async (): Promise<UserResponse> =>
    (await apiClient.get<UserResponse>('/auth/me')).data,
  updateProfile: async (payload: { full_name: string }): Promise<UserResponse> =>
    (await apiClient.patch<UserResponse>('/auth/me', payload)).data,
  changePassword: async (payload: { current_password: string; new_password: string }): Promise<MessageResponse> =>
    (await apiClient.post<MessageResponse>('/auth/change-password', payload)).data,
  deactivate: async (): Promise<MessageResponse> =>
    (await apiClient.post<MessageResponse>('/auth/deactivate')).data,
};

export const hospitalApi = {
  list: async (params: {
    page?: number;
    page_size?: number;
    q?: string;
    locality?: string;
    hospital_type?: string;
    require_emergency_flag?: boolean;
    require_trauma_flag?: boolean;
  }): Promise<PaginatedResponse<HospitalResponse>> =>
    (await apiClient.get<PaginatedResponse<HospitalResponse>>('/hospitals', { params })).data,
  detail: async (id: string): Promise<HospitalResponse> =>
    (await apiClient.get<HospitalResponse>(`/hospitals/${id}`)).data,
  recommend: async (payload: HospitalRecommendRequest): Promise<HospitalRecommendResponse> =>
    (await apiClient.post<HospitalRecommendResponse>('/hospitals/recommend', payload)).data,
};

export const predictionApi = {
  getFormSchema: async (): Promise<FormSchemaResponse> =>
    (await apiClient.get<FormSchemaResponse>('/predictions/form-schema')).data,
  create: async (payload: PredictionCreateRequest): Promise<PredictionResponse> =>
    (await apiClient.post<PredictionResponse>('/predictions', payload)).data,
  list: async (params: {
    page?: number;
    page_size?: number;
    severity?: string;
  }): Promise<PaginatedResponse<PredictionResponse>> =>
    (await apiClient.get<PaginatedResponse<PredictionResponse>>('/predictions', { params })).data,
  detail: async (id: string): Promise<PredictionResponse> =>
    (await apiClient.get<PredictionResponse>(`/predictions/${id}`)).data,
  remove: async (id: string): Promise<MessageResponse> =>
    (await apiClient.delete<MessageResponse>(`/predictions/${id}`)).data,
};

export const reportApi = {
  list: async (params: { page?: number; page_size?: number }): Promise<PaginatedResponse<ReportResponse>> =>
    (await apiClient.get<PaginatedResponse<ReportResponse>>('/reports', { params })).data,
  downloadPredictionPdf: async (predictionId: string): Promise<Blob> =>
    (await apiClient.post<Blob>(`/reports/prediction/${predictionId}/pdf`, null, { responseType: 'blob' })).data,
  downloadPredictionsCsv: async (severity?: string): Promise<Blob> =>
    (await apiClient.get<Blob>('/reports/predictions/csv', {
      params: severity ? { severity } : undefined,
      responseType: 'blob',
    })).data,
  downloadModelComparisonPdf: async (): Promise<Blob> =>
    (await apiClient.post<Blob>('/reports/admin/model-comparison/pdf', null, { responseType: 'blob' })).data,
  downloadModelComparisonCsv: async (): Promise<Blob> =>
    (await apiClient.get<Blob>('/reports/admin/model-comparison/csv', { responseType: 'blob' })).data,
};

export const analyticsApi = {
  userSummary: async (): Promise<UserSummary> =>
    (await apiClient.get<UserSummary>('/analytics/user/summary')).data,
  adminOverview: async (): Promise<AdminOverview> =>
    (await apiClient.get<AdminOverview>('/analytics/admin/overview')).data,
};

export const adminApi = {
  listUsers: async (params: { page?: number; page_size?: number; role?: string }): Promise<PaginatedResponse<UserResponse>> =>
    (await apiClient.get<PaginatedResponse<UserResponse>>('/admin/users', { params })).data,
  updateUser: async (
    id: string,
    payload: { full_name?: string; role?: 'user' | 'admin'; is_active?: boolean },
  ): Promise<UserResponse> =>
    (await apiClient.patch<UserResponse>(`/admin/users/${id}`, payload)).data,
  listDatasets: async (params: { page?: number; page_size?: number }): Promise<PaginatedResponse<DatasetResponse>> =>
    (await apiClient.get<PaginatedResponse<DatasetResponse>>('/admin/datasets', { params })).data,
  createDataset: async (payload: {
    name: string;
    description?: string | null;
    source_region?: string | null;
    original_filename: string;
    stored_file_path: string;
    file_size_bytes: number;
    row_count?: number | null;
    column_count?: number | null;
    status?: string;
  }): Promise<DatasetResponse> =>
    (await apiClient.post<DatasetResponse>('/admin/datasets', payload)).data,
  activateDataset: async (id: string): Promise<DatasetResponse> =>
    (await apiClient.post<DatasetResponse>(`/admin/datasets/${id}/activate`)).data,
  archiveDataset: async (id: string): Promise<DatasetResponse> =>
    (await apiClient.delete<DatasetResponse>(`/admin/datasets/${id}`)).data,
  listModels: async (params: { page?: number; page_size?: number }): Promise<PaginatedResponse<ModelRunResponse>> =>
    (await apiClient.get<PaginatedResponse<ModelRunResponse>>('/admin/models', { params })).data,
  activateModel: async (id: string): Promise<ModelRunResponse> =>
    (await apiClient.post<ModelRunResponse>(`/admin/models/${id}/activate`)).data,
  createHospital: async (payload: {
    hospital_slug: string;
    name: string;
    hospital_type?: string | null;
    address?: string | null;
    locality?: string | null;
    latitude: number;
    longitude: number;
    phone?: string | null;
    has_emergency_flag?: boolean | null;
    has_trauma_flag?: boolean | null;
    data_source: string;
  }): Promise<HospitalResponse> =>
    (await apiClient.post<HospitalResponse>('/admin/hospitals', payload)).data,
  archiveHospital: async (id: string): Promise<HospitalResponse> =>
    (await apiClient.delete<HospitalResponse>(`/admin/hospitals/${id}`)).data,
  listAuditLogs: async (params: { page?: number; page_size?: number; action_type?: string }): Promise<PaginatedResponse<AuditLogResponse>> =>
    (await apiClient.get<PaginatedResponse<AuditLogResponse>>('/admin/audit-logs', { params })).data,
};
