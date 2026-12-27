import type { Metadata } from "next";
import { Suspense } from "react";

import { Wizard } from "@/components/wizard/wizard";

export const metadata: Metadata = { title: "New analysis" };

export default function AnalyzePage() {
  return (
    <Suspense>
      <Wizard />
    </Suspense>
  );
}
