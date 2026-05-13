import React from "react";

import { SectionPage } from "@/features/routes/section-page";

export default async function Page({ params }: { params: Promise<{ section: string }> }) {
  const resolvedParams = await params;

  return <SectionPage section={resolvedParams.section} />;
}
