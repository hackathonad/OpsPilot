"use client";

import React from "react";

/**
 * ThemeProvider
 *
 * Wraps the application with theme context.
 * Currently a passthrough — wire up next-themes or a custom
 * theme solution in a future iteration.
 *
 * TODO: Integrate next-themes for dark/light mode toggling.
 */
interface ThemeProviderProps {
  children: React.ReactNode;
}

export function ThemeProvider({ children }: ThemeProviderProps) {
  return <>{children}</>;
}
