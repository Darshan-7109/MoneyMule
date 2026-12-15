
import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
});

// Investigation summary type
export interface Investigation {
  investigation_id: string;
  created_at: string;
  summary: {
    total_accounts: number;
    priority_counts: Record<string, number>;
  };
}

// Investigation list response
export interface InvestigationList {
  count: number;
  investigations: Investigation[];
}

// Fetch all investigations
export async function getInvestigations(): Promise<InvestigationList> {
  const response = await api.get<InvestigationList>("/investigations");
  return response.data;
}

// Fetch a single investigation with its account details
export async function getInvestigation(id: string) {
  const response = await api.get(`/investigations/${id}`);
  return response.data;
}

export default api;

export async function getAccountDetail(
  investigationId: string,
  accountId: string
) {
  const response = await api.get(
    `/investigations/${investigationId}/accounts/${accountId}`
  );

  return response.data;
}