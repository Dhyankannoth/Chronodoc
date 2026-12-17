import { SmokeLogin, type SmokeLoginProvider } from "@/components/ui/smoke-login";

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ??
  "http://localhost:8000";

interface AuthPageProps {
  initialMode?: "login" | "signup";
  onNavigate: (path: string) => void;
}

export function AuthPage({ initialMode = "login", onNavigate }: AuthPageProps) {
  const handleProviderSignIn = (provider: SmokeLoginProvider) => {
    window.location.assign(`${API_BASE_URL}/api/auth/${provider}`);
  };

  return (
    <SmokeLogin
      title={initialMode === "signup" ? "Get started" : "Welcome back"}
      subtitle="Sign in with GitHub or Google to continue."
      onProviderSignIn={handleProviderSignIn}
      onBack={() => onNavigate("/")}
    />
  );
}
