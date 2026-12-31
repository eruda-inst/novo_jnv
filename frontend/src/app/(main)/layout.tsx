import { ReactNode } from "react";
import type { Metadata } from "next";

export const metadata: Metadata = { title: "Início · Photon" };

export interface MainLayoutProps {
  children: ReactNode;
}

export default function MainLayout({ children }: Readonly<MainLayoutProps>) {
  return (
    <>
      <main>{children}</main>
    </>
  );
}
