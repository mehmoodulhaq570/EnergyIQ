import type { Metadata } from "next";

import { AdvisorChat } from "@/components/advisor/chat";

export const metadata: Metadata = { title: "Energy advisor" };

export default function AdvisorPage() {
  return <AdvisorChat />;
}
