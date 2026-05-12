import "@/styles/globals.css";

import type { Metadata } from "next";
import type { ReactNode } from "react";
import React from "react";

import { Providers } from "@/app/providers";

export const metadata: Metadata = {
  title: "Pixtrade",
  description: "Forex algorithmic trading operations dashboard",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
