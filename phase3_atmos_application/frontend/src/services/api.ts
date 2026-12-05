/** Centralized API client for ATMOS backend. */

import axios from 'axios';
import {
  DatasetOverview,
  HealthResponse,
  ResearchSummary,
  ROIListItem,
  ROIDetail,
  ROIPanelsResponse,
} from '../types/api';

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  async getHealth(): Promise<HealthResponse> {
    const response = await apiClient.get<HealthResponse>('/health');
    return response.data;
  },

  async getSummary(): Promise<ResearchSummary> {
    const response = await apiClient.get<ResearchSummary>('/research/summary');
    return response.data;
  },

  async getROIs(): Promise<ROIListItem[]> {
    const response = await apiClient.get<ROIListItem[]>('/research/rois');
    return response.data;
  },

  async getDatasetOverview(): Promise<DatasetOverview> {
    const response = await apiClient.get<DatasetOverview>('/research/dataset');
    return response.data;
  },

  async getROIDetail(roiId: string): Promise<ROIDetail> {
    const response = await apiClient.get<ROIDetail>(`/research/roi/${encodeURIComponent(roiId)}`);
    return response.data;
  },

  async getROIPanels(roiId: string): Promise<ROIPanelsResponse> {
    const response = await apiClient.get<ROIPanelsResponse>(`/research/roi/${encodeURIComponent(roiId)}/panels`);
    return response.data;
  },

  getBandImageUrl(roiId: string, source: string, bandName: string): string {
    return `/api/research/roi/${encodeURIComponent(roiId)}/band/${encodeURIComponent(source)}/${encodeURIComponent(bandName)}`;
  },
};

