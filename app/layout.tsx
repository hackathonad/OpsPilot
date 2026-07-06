import type { Metadata, Viewport } from "next";
import "./globals.css";
import { ThemeProvider } from "@/providers/ThemeProvider";

export const metadata: Metadata = {
  title: {
    default: "OpsPilot AI",
    template: "%s | OpsPilot AI",
  },
  description:
    "AI-powered operations platform that automates customer support, inventory, procurement, and analytics for growing businesses.",
  keywords: [
    "AI operations",
    "business automation",
    "inventory management",
    "customer support AI",
    "procurement",
    "analytics",
  ],
  authors: [{ name: "OpsPilot AI" }],
  creator: "OpsPilot AI",
  robots: {
    index: false, // Set to true when publicly launched
    follow: false,
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#070d1c",
};

interface RootLayoutProps {
  children: React.ReactNode;
}

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}
