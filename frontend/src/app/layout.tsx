import type { Metadata } from "next";
import logoFavicon from "@/assets/Logo.webp";
import { DashboardLayout } from "@/components/DashboardLayout";
import "./globals.css";

export const metadata: Metadata = {
  title: "RecuperaSimples XML | Auditoria Determinística PGDAS-D",
  description:
    "Motor determinístico de auditoria e recuperação de PIS/COFINS Monofásico e ICMS-ST para o Simples Nacional (Anexo I).",
  icons: {
    icon: logoFavicon.src,
    shortcut: logoFavicon.src,
    apple: logoFavicon.src,
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen bg-slate-50 text-slate-900">
        <DashboardLayout>{children}</DashboardLayout>
      </body>
    </html>
  );
}
