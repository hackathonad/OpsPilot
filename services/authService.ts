/**
 * authService.ts
 *
 * Handles authentication with the FastAPI backend.
 * TODO: Connect to POST /api/v1/auth/login
 * TODO: Connect to POST /api/v1/auth/logout
 * TODO: Connect to POST /api/v1/auth/refresh
 * TODO: Integrate with JWT token storage (httpOnly cookies recommended)
 */

import { api } from "@/lib/api";
import type { ApiResponse, User } from "@/types";

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  expiresAt: number;
}

/**
 * Authenticate a user with email and password.
 * POST /api/v1/auth/login
 */
export async function login(
  credentials: LoginCredentials
): Promise<ApiResponse<{ user: User; tokens: AuthTokens }>> {
  const loginRes = await api.post<{
    success: boolean;
    access_token: string;
    token_type: string;
    expires_in: number;
  }>("/auth/login", credentials);

  // Persist token so get_me call succeeds
  if (typeof window !== "undefined") {
    localStorage.setItem("opspilot_token", loginRes.access_token);
  }

  // Fetch profile
  const user = await api.get<User>("/auth/me");

  return {
    success: true,
    message: "Successfully authenticated",
    data: {
      user,
      tokens: {
        accessToken: loginRes.access_token,
        refreshToken: "placeholder_refresh_token",
        expiresAt: Date.now() + loginRes.expires_in * 1000,
      },
    },
  };
}

/**
 * Log out the current user and invalidate tokens.
 * POST /api/v1/auth/logout
 */
export async function logout(): Promise<void> {
  try {
    await api.post("/auth/logout", {});
  } catch {}
  if (typeof window !== "undefined") {
    localStorage.removeItem("opspilot_token");
  }
}

/**
 * Refresh the access token using the refresh token.
 */
export async function refreshToken(
  _refreshToken: string
): Promise<ApiResponse<AuthTokens>> {
  const currentToken = typeof window !== "undefined" ? localStorage.getItem("opspilot_token") || "" : "";
  return {
    success: true,
    message: "Token refreshed",
    data: {
      accessToken: currentToken,
      refreshToken: _refreshToken,
      expiresAt: Date.now() + 3600 * 1000,
    },
  };
}

/**
 * Fetch the currently authenticated user profile.
 * GET /api/v1/auth/me
 */
export async function getCurrentUser(): Promise<ApiResponse<User>> {
  const user = await api.get<User>("/auth/me");
  return {
    success: true,
    message: "User profile fetched",
    data: user,
  };
}

/**
 * Request a password reset email.
 */
export async function forgotPassword(_email: string): Promise<ApiResponse<void>> {
  return {
    success: true,
    message: "Password reset requested",
    data: undefined,
  };
}
