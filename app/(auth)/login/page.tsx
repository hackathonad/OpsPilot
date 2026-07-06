"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Zap } from "lucide-react";
import { cn } from "@/lib/utils";
import { login } from "@/services/authService";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError("Please fill in all fields.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await login({ email, password });
      if (res.success) {
        router.push("/");
      } else {
        setError(res.error ?? "Invalid credentials");
      }
    } catch (err: any) {
      setError(err?.message ?? "Failed to sign in. Please verify the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className={cn(
        "min-h-screen flex items-center justify-center p-4",
        "bg-[hsl(var(--bg-base))]"
      )}
    >
      {/* Background gradient blobs */}
      <div
        className="fixed inset-0 pointer-events-none overflow-hidden"
        aria-hidden="true"
      >
        <div
          className="absolute -top-40 -left-40 w-96 h-96 rounded-full opacity-20 blur-3xl"
          style={{
            background:
              "radial-gradient(circle, hsl(var(--color-primary)) 0%, transparent 70%)",
          }}
        />
        <div
          className="absolute -bottom-40 -right-40 w-96 h-96 rounded-full opacity-15 blur-3xl"
          style={{
            background:
              "radial-gradient(circle, hsl(var(--color-accent)) 0%, transparent 70%)",
          }}
        />
      </div>

      {/* Card */}
      <div
        className={cn(
          "relative z-10 w-full max-w-md",
          "glass-elevated rounded-[var(--radius-xl)] p-8",
          "shadow-[var(--shadow-lg)]",
          "animate-fade-in"
        )}
      >
        {/* Logo */}
        <div className="flex flex-col items-center mb-8">
          <div
            className={cn(
              "flex items-center justify-center w-14 h-14 rounded-2xl mb-4",
              "bg-gradient-to-br from-[hsl(var(--color-primary))] to-[hsl(var(--color-accent))]",
              "shadow-[var(--shadow-glow)]"
            )}
          >
            <Zap className="w-7 h-7 text-white" strokeWidth={2.5} />
          </div>
          <h1 className="text-2xl font-bold gradient-text">OpsPilot AI</h1>
          <p className="text-sm text-[hsl(var(--text-muted))] mt-1">
            Sign in to your operations platform
          </p>
        </div>

        {/* Error message */}
        {error && (
          <div className="mb-4 p-3 rounded-[var(--radius-md)] bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs font-medium">
            {error}
          </div>
        )}

        {/* Form */}
        <form
          aria-label="Sign in form"
          onSubmit={handleSubmit}
          className="space-y-4"
        >
          {/* Email */}
          <div>
            <label
              htmlFor="login-email"
              className="block text-sm font-medium text-[hsl(var(--text-secondary))] mb-1.5"
            >
              Email address
            </label>
            <input
              id="login-email"
              type="email"
              autoComplete="email"
              placeholder="you@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={loading}
              className={cn(
                "w-full px-4 py-2.5 rounded-[var(--radius-md)]",
                "bg-[hsl(var(--bg-surface))] border border-[hsl(var(--border-default))]",
                "text-sm text-[hsl(var(--text-primary))]",
                "placeholder:text-[hsl(var(--text-muted))]",
                "focus:outline-none focus:border-[hsl(var(--color-primary)/0.6)]",
                "focus:ring-1 focus:ring-[hsl(var(--color-primary)/0.3)]",
                "transition-all duration-[var(--transition-base)]"
              )}
            />
          </div>

          {/* Password */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label
                htmlFor="login-password"
                className="text-sm font-medium text-[hsl(var(--text-secondary))]"
              >
                Password
              </label>
              <button
                type="button"
                className="text-xs text-[hsl(var(--color-primary))] hover:underline"
              >
                Forgot password?
              </button>
            </div>
            <input
              id="login-password"
              type="password"
              autoComplete="current-password"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={loading}
              className={cn(
                "w-full px-4 py-2.5 rounded-[var(--radius-md)]",
                "bg-[hsl(var(--bg-surface))] border border-[hsl(var(--border-default))]",
                "text-sm text-[hsl(var(--text-primary))]",
                "placeholder:text-[hsl(var(--text-muted))]",
                "focus:outline-none focus:border-[hsl(var(--color-primary)/0.6)]",
                "focus:ring-1 focus:ring-[hsl(var(--color-primary)/0.3)]",
                "transition-all duration-[var(--transition-base)]"
              )}
            />
          </div>

          {/* Submit */}
          <button
            id="login-submit-btn"
            type="submit"
            disabled={loading}
            className={cn(
              "w-full py-2.5 mt-2 rounded-[var(--radius-md)]",
              "bg-gradient-to-r from-[hsl(var(--color-primary))] to-[hsl(var(--color-accent))]",
              "text-sm font-semibold text-white",
              "hover:opacity-90 active:opacity-80 disabled:opacity-50",
              "transition-all duration-[var(--transition-base)]",
              "shadow-[var(--shadow-glow)]"
            )}
          >
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>

        {/* Divider */}
        <div className="flex items-center gap-3 my-6">
          <div className="flex-1 h-px bg-[hsl(var(--border-subtle))]" />
          <span className="text-xs text-[hsl(var(--text-muted))]">or</span>
          <div className="flex-1 h-px bg-[hsl(var(--border-subtle))]" />
        </div>

        {/* SSO placeholder */}
        <button
          type="button"
          className={cn(
            "w-full py-2.5 rounded-[var(--radius-md)]",
            "bg-[hsl(var(--bg-surface))] border border-[hsl(var(--border-default))]",
            "text-sm font-medium text-[hsl(var(--text-secondary))]",
            "hover:bg-[hsl(var(--bg-hover))] hover:text-[hsl(var(--text-primary))]",
            "transition-all duration-[var(--transition-base)]"
          )}
        >
          Continue with SSO
        </button>

        <p className="mt-6 text-center text-xs text-[hsl(var(--text-muted))]">
          Don&apos;t have an account?{" "}
          <Link
            href="#"
            className="text-[hsl(var(--color-primary))] hover:underline font-medium"
          >
            Request access
          </Link>
        </p>
      </div>
    </div>
  );
}
