import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "@/components/AuthForm";

export const metadata: Metadata = { title: "Create account" };

export default function Register() {
  return (
    <Suspense>
      <AuthForm mode="register" />
    </Suspense>
  );
}
