import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Dashboard } from "@/components/dashboard/dashboard";
import type { AnalysisResponse } from "@/lib/types";

import analysisJson from "../fixtures/analysis.json";
import { renderWithProviders } from "../render";

const saved = { ...(analysisJson as unknown as AnalysisResponse), id: "a1", saved: true, share_token: null };

describe("sharing", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("creates, copies and removes a share link", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) =>
      init?.method === "DELETE" ? new Response(null, { status: 204 }) : new Response(JSON.stringify({ share_token: "tok123" }), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    renderWithProviders(<Dashboard analysis={saved} />);
    await user.click(screen.getByRole("button", { name: "Copy share link" }));
    await waitFor(() => expect(screen.getByRole("button", { name: "Link copied" })).toBeInTheDocument());
    expect(writeText).toHaveBeenCalledWith(`${window.location.origin}/shared/tok123`);

    await user.click(screen.getByRole("button", { name: "Stop sharing" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Stop sharing" })).not.toBeInTheDocument());
    expect(fetchMock.mock.calls.at(-1)?.[1]?.method).toBe("DELETE");
  });

  it("shows an error when sharing fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("{}", { status: 500 })));
    renderWithProviders(<Dashboard analysis={saved} />);
    await userEvent.click(screen.getByRole("button", { name: "Copy share link" }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Something went wrong."));
  });
});
