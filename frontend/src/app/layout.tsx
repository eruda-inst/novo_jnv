import type { Metadata, Viewport } from "next";
import "@/app/globals.css";

export const metadata: Metadata = {
  title: "Login • Photon",
  description:
    "Plataforma de gerenciamento e automação de redes. Desenvolvida para unificar o monitoramento, o diagnóstico e a configuração em infraestruturas de múltiplos fabricantes (OLTs, roteadores e switches).",
};

export const viewport: Viewport = { themeColor: "#000000" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pt-br" className={`h-full antialiased dark`}>
      <body>{children}</body>
    </html>
  );
}
