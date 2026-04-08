/**
 * APEX App
 * ========
 * Root component with Google OAuth login flow.
 *
 * Three-panel layout (after login):
 *   Left:   Navigation + Task Board
 *   Center: Chat Interface (main interaction)
 *   Right:  Week Blueprint / Simulation status
 */

import React, { useEffect, useState } from "react";
import { ChatInterface } from "./components/Chat/ChatInterface";
import { BlueprintView } from "./components/WeekBlueprint/BlueprintView";
import { getGoogleLoginUrl } from "./services/api";

const API_BASE_URL = process.env.REACT_APP_API_URL ?? "http://localhost:8000";

interface UserInfo {
  user_id: string;
  name: string;
  email: string;
  picture: string;
  token: string;
}

/** Parse auth data from URL hash fragment (set by backend OAuth callback). */
function parseAuthCallback(): UserInfo | null {
  const hash = window.location.hash;
  if (!hash.includes("/auth-callback?")) return null;

  const paramStr = hash.split("?")[1];
  if (!paramStr) return null;

  const params = new URLSearchParams(paramStr);
  const user_id = params.get("user_id");
  const token = params.get("token");

  if (!user_id || !token) return null;

  return {
    user_id,
    token,
    name: params.get("name") ?? "",
    email: params.get("email") ?? "",
    picture: params.get("picture") ?? "",
  };
}

/** Load saved user from localStorage. */
function loadUser(): UserInfo | null {
  const raw = localStorage.getItem("apex_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

/** Save user to localStorage. */
function saveUser(user: UserInfo): void {
  localStorage.setItem("apex_user", JSON.stringify(user));
  localStorage.setItem("apex_user_id", user.user_id);
  localStorage.setItem("apex_token", user.token);
}

/** Clear user from localStorage. */
function clearUser(): void {
  localStorage.removeItem("apex_user");
  localStorage.removeItem("apex_user_id");
  localStorage.removeItem("apex_token");
}

function App() {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [activeTab, setActiveTab] = useState<"chat" | "blueprint">("chat");

  // On mount: check for auth callback or existing session
  useEffect(() => {
    // 1. Check if returning from OAuth
    const callbackUser = parseAuthCallback();
    if (callbackUser) {
      saveUser(callbackUser);
      setUser(callbackUser);
      // Clean the URL hash
      window.history.replaceState(null, "", window.location.pathname);
      return;
    }

    // 2. Check for existing session
    const existing = loadUser();
    if (existing) {
      setUser(existing);
    }
  }, []);

  const handleLogout = () => {
    clearUser();
    setUser(null);
  };

  // ── Not logged in: show login screen ──
  if (!user) {
    return <LoginScreen />;
  }

  // ── Logged in: show main app ──
  return (
    <div className="min-h-screen bg-gray-100 font-sans">
      {/* Skip to main content */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2
                   bg-blue-600 text-white px-4 py-2 rounded z-50 focus:outline-none"
      >
        Skip to main content
      </a>

      {/* Top Navigation */}
      <nav
        role="navigation"
        aria-label="Main navigation"
        className="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between"
      >
        <div className="flex items-center gap-3">
          <img src="/apex-logo.png" alt="APEX" className="w-8 h-8 rounded-lg object-cover" />
          <span className="font-bold text-gray-900">APEX</span>
          <span className="hidden sm:block text-xs text-gray-400">
            Autonomous Predictive Executive
          </span>
        </div>

        {/* Mobile tab switcher */}
        <div className="flex md:hidden gap-1" role="tablist" aria-label="View selector">
          <button
            role="tab"
            aria-selected={activeTab === "chat"}
            onClick={() => setActiveTab("chat")}
            className={`px-3 py-1.5 text-sm rounded-lg font-medium transition-colors
              ${activeTab === "chat" ? "bg-blue-600 text-white" : "text-gray-600 hover:bg-gray-100"}`}
          >
            Chat
          </button>
          <button
            role="tab"
            aria-selected={activeTab === "blueprint"}
            onClick={() => setActiveTab("blueprint")}
            className={`px-3 py-1.5 text-sm rounded-lg font-medium transition-colors
              ${activeTab === "blueprint" ? "bg-blue-600 text-white" : "text-gray-600 hover:bg-gray-100"}`}
          >
            Blueprint
          </button>
        </div>

        {/* User profile + logout */}
        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500 hidden md:block">
            Powered by Gemini 2.5 Flash
          </span>
          <div className="flex items-center gap-2">
            {user.picture ? (
              <img
                src={user.picture}
                alt={user.name}
                className="w-7 h-7 rounded-full"
                referrerPolicy="no-referrer"
              />
            ) : (
              <div className="w-7 h-7 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center text-xs font-bold">
                {user.name?.charAt(0)?.toUpperCase() ?? "U"}
              </div>
            )}
            <span className="text-sm text-gray-700 hidden md:block">{user.name}</span>
            <button
              onClick={handleLogout}
              className="text-xs text-gray-400 hover:text-red-500 transition-colors ml-1"
              aria-label="Sign out"
              title="Sign out"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main
        id="main-content"
        className="max-w-7xl mx-auto p-4 h-[calc(100vh-64px)] flex gap-4"
      >
        {/* Chat Panel */}
        <section
          aria-label="Chat"
          role="tabpanel"
          className={`flex-1 min-w-0 h-full ${activeTab !== "chat" ? "hidden md:flex" : "flex"} flex-col`}
        >
          <ChatInterface userId={user.user_id} apiBaseUrl={API_BASE_URL} />
        </section>

        {/* Blueprint Panel */}
        <aside
          aria-label="Week blueprint"
          role="tabpanel"
          className={`w-80 flex-shrink-0 h-full overflow-y-auto bg-white rounded-xl shadow-sm border border-gray-200
            ${activeTab !== "blueprint" ? "hidden md:block" : "block w-full"}`}
        >
          <BlueprintView />
        </aside>
      </main>
    </div>
  );
}

// ── Login Screen ──────────────────────────────────────────────────

const LoginScreen: React.FC = () => {
  const handleLogin = () => {
    window.location.href = getGoogleLoginUrl();
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-950 to-indigo-950 flex items-center justify-center p-4">
      <div className="max-w-md w-full">
        {/* Logo + branding */}
        <div className="text-center mb-8">
          <img src="/apex-logo.png" alt="APEX" className="w-20 h-20 rounded-2xl shadow-lg shadow-blue-500/25 mb-6 object-cover" />
          <h1 className="text-3xl font-bold text-white mb-2">APEX</h1>
          <p className="text-blue-200 text-sm">Autonomous Predictive Executive</p>
        </div>

        {/* Login card */}
        <div className="bg-white/10 backdrop-blur-lg rounded-2xl border border-white/20 p-8 shadow-2xl">
          <h2 className="text-white text-lg font-semibold text-center mb-2">
            Welcome to APEX
          </h2>
          <p className="text-blue-200 text-sm text-center mb-8">
            Your AI assistant that manages your schedule, tasks, and information.
            Connect your Google account to get started.
          </p>

          {/* Feature highlights */}
          <div className="space-y-3 mb-8">
            {[
              { icon: "📅", label: "Smart calendar management" },
              { icon: "📧", label: "Email intelligence & drafting" },
              { icon: "🧠", label: "SimWeek - AI week simulation" },
              { icon: "✅", label: "Proactive task tracking" },
            ].map(({ icon, label }) => (
              <div key={label} className="flex items-center gap-3 text-blue-100 text-sm">
                <span className="text-lg">{icon}</span>
                <span>{label}</span>
              </div>
            ))}
          </div>

          {/* Google sign-in button */}
          <button
            onClick={handleLogin}
            className="w-full flex items-center justify-center gap-3 bg-white text-gray-800 font-medium
                       py-3 px-4 rounded-xl hover:bg-gray-50 transition-all duration-200
                       shadow-lg hover:shadow-xl active:scale-[0.98]
                       focus:outline-none focus:ring-2 focus:ring-blue-400 focus:ring-offset-2 focus:ring-offset-transparent"
          >
            <svg className="w-5 h-5" viewBox="0 0 24 24">
              <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 01-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z" />
              <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" />
              <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" />
              <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" />
            </svg>
            Sign in with Google
          </button>

          <p className="text-blue-300/60 text-xs text-center mt-6">
            APEX accesses your Calendar, Gmail (read-only), and Tasks
            to provide personalized assistance.
          </p>
        </div>

        {/* Footer */}
        <p className="text-blue-300/40 text-xs text-center mt-6">
          Powered by Gemini 2.5 Flash
        </p>
      </div>
    </div>
  );
};

export default App;
