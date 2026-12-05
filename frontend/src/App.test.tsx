// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

test("renders Saved demo only badge and demo data when API is down", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Connection refused")));

  render(<App apiBaseUrl="http://127.0.0.1:8000" />);

  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("FixMyBlock — Philly");
  await waitFor(() => {
    expect(screen.getByTestId("api-status-badge").textContent).toContain("Saved demo only");
  });
  expect(screen.getByText(/Showing saved demo cases — live API not connected/)).toBeTruthy();
  expect(screen.getByText(/Median 24\.1 days/)).toBeTruthy();
});

test("renders Live API: connected badge when /health responds", async () => {
  const fetchMock = vi.fn().mockResolvedValue(
    new Response(
      JSON.stringify({
        status: "ok",
        model: "ViT-B-32",
        model_version: "clip-ViT-B-32-zero-shot-prompts-v1",
        db: "ok",
        model_ready: true,
      }),
      { status: 200, headers: { "Content-Type": "application/json" } },
    ),
  );
  vi.stubGlobal("fetch", fetchMock);

  render(<App apiBaseUrl="http://127.0.0.1:8000" />);

  await waitFor(() => {
    expect(screen.getByTestId("api-status-badge").textContent).toContain("Live API: connected");
  });
});

test("tapping Top-2 updates Routing and WaitTime cards", async () => {
  render(<App initialMode="demo" initialDemoId="pothole-woodland" />);

  expect(screen.getAllByText("Street Defect").length).toBeGreaterThanOrEqual(1);
  const radios = screen.getAllByRole("radio");
  fireEvent.click(radios[1]); // Top-2 for pothole-woodland is Dangerous Sidewalk (sidewalk)

  await waitFor(() => {
    expect(screen.getByRole("heading", { name: "Where does it go?" }).closest("section")?.textContent).toContain(
      "Dangerous Sidewalk",
    );
  });
});

test("rejects photos over 10 MB client-side without a network call", async () => {
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);

  render(<App initialMode="live" apiBaseUrl="http://127.0.0.1:8000" />);

  const input = screen.getByLabelText("Upload a photo (JPEG or PNG under 10 MB)");
  const oversized = new File([new Uint8Array(16)], "huge.jpg", { type: "image/jpeg" });
  Object.defineProperty(oversized, "size", { value: 11 * 1024 * 1024 });

  fireEvent.change(input, { target: { files: [oversized] } });

  await waitFor(() => {
    expect(screen.getByRole("alert").textContent).toContain("Photo must be under 10 MB.");
  });
  expect(fetchMock).not.toHaveBeenCalled();
});

test("shows independent WaitTime card error without hiding Top-3 or Routing cards", async () => {
  const fetchMock = vi.fn((input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith("/health")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            status: "ok",
            model: "ViT-B-32",
            model_version: "clip-ViT-B-32-zero-shot-prompts-v1",
            db: "ok",
            model_ready: true,
          }),
          { status: 200 },
        ),
      );
    }
    if (url.includes("/history")) {
      return Promise.resolve(
        new Response(JSON.stringify({ code: "DATABASE_UNAVAILABLE", detail: "DB down" }), {
          status: 503,
        }),
      );
    }
    if (url.includes("/nearby")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            available: true,
            reason: null,
            same_category: [],
            related_category: [],
            total_count: 0,
            same_category_count: 0,
            related_category_count: 0,
            radius_m: 200,
            days: 90,
            as_of: "2026-11-03T07:46:45+00:00",
            ingested_at: "2026-12-05T02:23:31+00:00",
            window_start: "2026-09-07T00:00:00+00:00",
            window_end: "2026-11-03T07:46:45+00:00",
            coverage_complete: false,
          }),
          { status: 200 },
        ),
      );
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
  vi.stubGlobal("fetch", fetchMock);

  render(<App initialMode="live" apiBaseUrl="http://127.0.0.1:8000" />);

  const radios = screen.getAllByRole("radio");
  fireEvent.click(radios[1]);

  await waitFor(() => {
    expect(screen.getByText("Wait time unavailable right now — try again.")).toBeTruthy();
  });
  expect(screen.getByRole("heading", { name: "Where does it go?" })).toBeTruthy();
  expect(screen.getByText("No similar reports nearby in the last 90 days.")).toBeTruthy();
});
