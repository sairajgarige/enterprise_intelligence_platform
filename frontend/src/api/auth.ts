import { apiClient } from "./client";
import type { AuthTokenResponse, UserProfile } from "../types/auth";

export interface RegisterPayload {
  email: string;
  full_name: string;
  password: string;
  organization_name?: string;
  invitation_token?: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface ProfileUpdatePayload {
  full_name?: string;
  current_password?: string;
  new_password?: string;
}

export async function loginApi(payload: LoginPayload): Promise<AuthTokenResponse> {
  const { data } = await apiClient.post<AuthTokenResponse>("/auth/login", payload);
  return data;
}

export async function registerApi(payload: RegisterPayload): Promise<AuthTokenResponse> {
  const { data } = await apiClient.post<AuthTokenResponse>("/auth/register", payload);
  return data;
}

export async function refreshSessionApi(): Promise<AuthTokenResponse> {
  const { data } = await apiClient.post<AuthTokenResponse>("/auth/refresh", {});
  return data;
}

export async function logoutApi(revokeAll = false): Promise<void> {
  await apiClient.post("/auth/logout", { revoke_all: revokeAll });
}

export async function fetchCurrentUser(): Promise<UserProfile> {
  const { data } = await apiClient.get<UserProfile>("/auth/me");
  return data;
}

export async function updateCurrentUser(payload: ProfileUpdatePayload): Promise<UserProfile> {
  const { data } = await apiClient.patch<UserProfile>("/auth/me", payload);
  return data;
}

export async function requestPasswordResetApi(email: string): Promise<{
  message: string;
  dev_reset_token?: string | null;
}> {
  const { data } = await apiClient.post("/auth/password-reset/request", { email });
  return data;
}

export async function confirmPasswordResetApi(token: string, newPassword: string): Promise<{
  message: string;
}> {
  const { data } = await apiClient.post("/auth/password-reset/confirm", {
    token,
    new_password: newPassword,
  });
  return data;
}
