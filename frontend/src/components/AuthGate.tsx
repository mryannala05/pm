"use client";

import { useEffect, useState } from "react";
import { KanbanBoard } from "@/components/KanbanBoard";
import { LoginForm } from "@/components/LoginForm";
import { getSession, login, logout } from "@/lib/auth";

type Status = "loading" | "signed-out" | "signed-in" | "error";

export const AuthGate = () => {
  const [status, setStatus] = useState<Status>("loading");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    getSession()
      .then((session) => {
        if (active) setStatus(session.authenticated ? "signed-in" : "signed-out");
      })
      .catch(() => {
        if (active) {
          setError("Unable to connect to the server.");
          setStatus("error");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const retrySession = async () => {
    setStatus("loading");
    setError("");
    try {
      const session = await getSession();
      setStatus(session.authenticated ? "signed-in" : "signed-out");
    } catch {
      setError("Unable to connect to the server.");
      setStatus("error");
    }
  };

  const handleLogin = async (username: string, password: string) => {
    await login(username, password);
    setError("");
    setStatus("signed-in");
  };

  const handleLogout = async () => {
    try {
      await logout();
      setStatus("signed-out");
    } catch {
      setError("Unable to sign out. Please try again.");
    }
  };

  if (status === "loading") {
    return <main className="p-8 text-sm text-[var(--gray-text)]">Checking session...</main>;
  }
  if (status === "error") {
    return (
      <main className="p-8 text-sm">
        <p role="alert" className="text-red-700">{error}</p>
        <button
          type="button"
          onClick={() => void retrySession()}
          className="mt-4 text-[var(--primary-blue)]"
        >
          Retry
        </button>
      </main>
    );
  }
  if (status === "signed-out") {
    return <LoginForm onLogin={handleLogin} />;
  }

  return (
    <>
      {error && <p role="alert" className="px-6 pt-4 text-sm text-red-700">{error}</p>}
      <KanbanBoard onLogout={handleLogout} />
    </>
  );
};
