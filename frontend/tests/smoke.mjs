import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { performance } from "node:perf_hooks";
import { fileURLToPath } from "node:url";

import { chromium } from "playwright-core";

const TESTS_DIR = path.dirname(fileURLToPath(import.meta.url));
const FRONTEND_DIR = path.resolve(TESTS_DIR, "..");

function parseArgs(argv) {
  const args = {
    url: null,
    expectMode: "demo",
    rounds: 1,
    output: null,
    port: 4173,
    blockApi: false,
    verifyInputs: false,
    verifyAccessibility: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (flag === "--url") args.url = argv[++i];
    else if (flag === "--expect-mode") args.expectMode = argv[++i];
    else if (flag === "--rounds") args.rounds = Number(argv[++i]);
    else if (flag === "--output") args.output = argv[++i];
    else if (flag === "--block-api") args.blockApi = true;
    else if (flag === "--verify-inputs") args.verifyInputs = true;
    else if (flag === "--verify-accessibility") args.verifyAccessibility = true;
    else if (flag === "--port") args.port = Number(argv[++i]);
  }
  return args;
}

function findChromeExecutable() {
  const candidates = [
    process.env.CHROME_PATH,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ].filter(Boolean);
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  throw new Error("Could not find a Chrome or Chromium executable for Playwright smoke test.");
}

async function waitForHttp(url, timeoutMs = 15000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const response = await fetch(url);
      if (response.ok) return;
    } catch {
      // Wait for preview server to bind.
    }
    await new Promise((resolve) => setTimeout(resolve, 150));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

async function checkSavedCases(page) {
  const expected = [
    "Pothole Repair", "Abandoned Vehicle", "Graffiti Removal",
    "Illegal Dumping", "Street Light Outage", "Dangerous Sidewalk",
  ];
  const demos = page.getByRole("group", { name: "Pre-loaded demo photos" });
  assert.equal(await demos.getByRole("button").count(), expected.length);
  for (const label of expected) {
    await demos.getByRole("button", { name: new RegExp(label) }).click();
    const suggestions = page.getByRole("radiogroup", { name: "Top 3 category suggestions" });
    await suggestions.getByRole("radio", { name: new RegExp(`#1 ${label}`) }).waitFor();
    assert.equal(await suggestions.getByRole("radio").count(), 3);
    const history = page.locator('[aria-labelledby="wait-time-heading"]');
    const routing = page.getByRole("link", { name: /Report to Philly 311/ });
    assert.equal(await routing.getAttribute("href"), "https://iframe.publicstuff.com/#?client_id=242");
    await history.getByText(/730 days/).waitFor();
    await page.getByRole("heading", { name: "Was it already reported?" }).waitFor();
  }
  return expected.length;
}

async function checkResidentInputs(page) {
  await page.getByRole("button", { name: /No photo\?/ }).click();
  await page.getByLabel("What does the problem look like?").fill("A deep pothole in the roadway asphalt");
  await page.getByLabel("Philadelphia ZIP code for text mode").fill("19143");
  await page.getByRole("button", { name: "Use ZIP" }).click();
  await page.getByRole("button", { name: /Match category/ }).click();
  await page.getByRole("heading", { name: /Text match.*what could it be/ }).waitFor();
  await page.getByRole("radio", { name: /#1 Pothole Repair/ }).waitFor();
  await page.getByRole("button", { name: /Back to photo mode/ }).click();

  // Use approved demo content in a phone-sized JPEG with enough padding to force preparation.
  const jpeg = await page.evaluate(async () => {
    const image = new Image();
    image.src = new URL("demo-photos/pothole-woodland.jpg", location.href).href;
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = 4032;
    canvas.height = Math.round(4032 * image.naturalHeight / image.naturalWidth);
    canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/jpeg", 0.9).split(",")[1];
  });
  const image = Buffer.from(jpeg, "base64");
  const original = Buffer.alloc(Math.max(image.length, 10 * 1024 * 1024));
  image.copy(original);
  const uploadResponse = page.waitForResponse((response) =>
    new URL(response.url()).pathname === "/api/classify" && response.request().method() === "POST");
  await page.getByLabel(/Upload a photo/).setInputFiles({
    name: "phone-photo.jpg",
    mimeType: "image/jpeg",
    buffer: original,
  });
  const response = await uploadResponse;
  assert.ok(response.ok(), `Phone photo upload returned HTTP ${response.status()}`);
  const uploadedPhotoBytes = await page.evaluate(() => window.__smokePhotoBytes);
  assert.ok(uploadedPhotoBytes > 0 && uploadedPhotoBytes < 4 * 1024 * 1024);
  await page.getByRole("heading", { name: "What is it?" }).waitFor();
  assert.equal(await page.getByRole("radio").count(), 3);
  await page.getByText(/citywide median, based on/).waitFor();
  return { text_matches: 3, phone_input_bytes: original.length, uploaded_photo_bytes: uploadedPhotoBytes };
}

async function checkAccessibility(page) {
  const photos = page.locator(".demo-strip img, .active-photo-preview img");
  const altTexts = await photos.evaluateAll((images) => images.map((image) => image.alt.trim()));
  assert.equal(altTexts.length, 7, "Expected six thumbnails and the active photo");
  assert.ok(altTexts.every(Boolean), "A demo photo is missing a text description");

  const order = [];
  let foundLink = false;
  let foundCategory = false;
  let uploadFocus = false;
  let cameraFocus = false;
  for (let i = 0; i < 24 && !foundLink; i += 1) {
    await page.keyboard.press("Tab");
    const focus = await page.evaluate(() => {
      const element = document.activeElement;
      const visibleTarget = element.closest(".file-button") || element;
      const style = getComputedStyle(visibleTarget);
      return {
        label: (element.getAttribute("aria-label") || element.textContent || "").trim(),
        role: element.getAttribute("role"),
        tag: element.tagName,
        visible: style.outlineStyle !== "none" && parseFloat(style.outlineWidth) >= 1,
      };
    });
    assert.ok(focus.visible, `Missing keyboard focus indicator on ${focus.label}`);
    order.push(focus.label.split("\n")[0].trim());
    uploadFocus ||= focus.label.startsWith("Upload a photo");
    cameraFocus ||= focus.label.startsWith("Take a photo");
    if (focus.role === "radio") {
      assert.equal(focus.tag, "BUTTON");
      assert.match(focus.label, /#1 Pothole Repair/);
      const radios = page.getByRole("radio");
      await page.keyboard.press("ArrowDown");
      await radios.nth(1).waitFor();
      assert.equal(await radios.nth(1).getAttribute("aria-checked"), "true");
      await page.keyboard.press("ArrowUp");
      assert.equal(await radios.nth(0).getAttribute("aria-checked"), "true");
      foundCategory = true;
    }
    foundLink = focus.label.includes("Report to Philly 311");
  }
  assert.ok(uploadFocus && cameraFocus && foundCategory && foundLink, "Incomplete keyboard path");

  const history = page.getByRole("region", { name: "How long does it usually take?" });
  await history.getByText(/based on[\s\S]*closed reports/i).first().waitFor();
  const results = await history.ariaSnapshot();
  assert.match(results, /median/i);
  assert.match(results, /based on[\s\S]*closed reports/i);
  return { alt_text_photos: altTexts.length, keyboard_order: order, median_accessibility_tree: results };
}

async function run() {
  const args = parseArgs(process.argv.slice(2));
  let server = null;
  let baseUrl = args.url;

  if (!baseUrl) {
    baseUrl = `http://localhost:${args.port}`;
    server = spawn(
      "npx",
      ["vite", "preview", "--host", "127.0.0.1", "--port", String(args.port), "--strictPort"],
      { cwd: FRONTEND_DIR, stdio: "pipe" },
    );
    await waitForHttp(baseUrl);
  }

  const executablePath = findChromeExecutable();
  const browser = await chromium.launch({
    executablePath,
    headless: true,
    args: ["--no-sandbox", "--enable-webgl", "--use-gl=angle", "--use-angle=swiftshader"],
  });

  try {
    const desktop = await browser.newPage({ viewport: { width: 1280, height: 860 } });
    const consoleErrors = [];
    desktop.on("pageerror", (err) => consoleErrors.push(err.message));

    if (args.verifyInputs) {
      await desktop.addInitScript(() => {
        const fetchPage = window.fetch;
        window.fetch = function (url, options) {
          const photo = options?.body instanceof FormData ? options.body.get("photo") : null;
          if (photo instanceof Blob) window.__smokePhotoBytes = photo.size;
          return fetchPage.call(window, url, options);
        };
      });
    }
    let blockedRequests = 0;
    if (args.blockApi) {
      await desktop.route("**/api/**", (route) => {
        blockedRequests += 1;
        return route.abort();
      });
    }
    const coldStart = performance.now();
    await desktop.goto(baseUrl, { waitUntil: "domcontentloaded" });
    await desktop.getByRole("heading", { name: "What is it?" }).waitFor({ timeout: 10000 });
    await desktop.getByRole("heading", { name: "Where does it go?" }).waitFor({ timeout: 10000 });
    await desktop.getByRole("heading", { name: "How long does it usually take?" }).waitFor({
      timeout: 10000,
    });
    const firstCardMs = performance.now() - coldStart;
    assert.ok(firstCardMs < 3000, `Expected first card under 3s, got ${firstCardMs.toFixed(1)} ms`);

    const expectedBadge =
      args.expectMode === "live" ? "Live API: connected" : "Saved demo only";
    await desktop.waitForFunction(
      (text) => {
        const badge = document.querySelector('[data-testid="api-status-badge"]');
        return badge && badge.textContent && badge.textContent.includes(text);
      },
      expectedBadge,
      { timeout: 10000 },
    );

    const badgeText = await desktop.getByTestId("api-status-badge").textContent();
    assert.ok(badgeText?.includes(expectedBadge), `Unexpected badge text: ${badgeText}`);

    const accessibility = args.verifyAccessibility ? await checkAccessibility(desktop) : null;

    // Measure clicking a demo photo end-to-end.
    const roundTimingsMs = [];
    const targetThumb = desktop.getByRole("button", { name: /Graffiti Removal/i });
    for (let r = 0; r < args.rounds; r += 1) {
      const resetThumb = desktop.getByRole("button", { name: /Pothole Repair/i });
      if (r > 0) {
        await resetThumb.click();
        await desktop.getByText(/Street Defect/).first().waitFor({ timeout: 10000 });
      }
      const start = performance.now();
      await targetThumb.click();
      await desktop
        .getByRole("radio", { name: /#1 Graffiti Removal/i })
        .waitFor({ timeout: 10000 });
      await desktop
        .getByRole("heading", { name: "Where does it go?" })
        .locator("..")
        .getByText("Community Life Improvement Program")
        .waitFor({ timeout: 10000 });
      await desktop
        .getByRole("heading", { name: "How long does it usually take?" })
        .locator("..")
        .getByText(/Graffiti Removal|Wait time unavailable/)
        .first()
        .waitFor({ timeout: 10000 });
      const elapsed = performance.now() - start;
      roundTimingsMs.push(Number(elapsed.toFixed(2)));
      assert.ok(elapsed < 10000, `Demo selection exceeded 10s target: ${elapsed.toFixed(1)} ms`);
    }

    const savedCases = args.expectMode === "demo" ? await checkSavedCases(desktop) : null;
    const residentInputs = args.verifyInputs ? await checkResidentInputs(desktop) : null;
    if (args.blockApi) assert.ok(blockedRequests > 0, "The outage test never blocked an API request");

    // Stop the desktop map before measuring a fresh mobile context.
    await desktop.close();
    const mobile = await browser.newPage({
      viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true,
    });
    if (args.blockApi) await mobile.route("**/api/**", (route) => route.abort());
    const mobileStart = performance.now();
    await mobile.goto(baseUrl, { waitUntil: "domcontentloaded" });
    await mobile.getByRole("heading", { name: "What is it?" }).waitFor({ timeout: 10000 });
    const mobileFirstCardMs = performance.now() - mobileStart;
    assert.ok(mobileFirstCardMs < 3000, `Mobile first card took ${mobileFirstCardMs.toFixed(1)} ms`);
    const cardOrder = await mobile.locator("#top-three-heading, #routing-heading, #wait-time-heading, #duplicates-heading").evaluateAll((headings) => headings.map((heading) => heading.id));
    assert.deepEqual(cardOrder, ["top-three-heading", "routing-heading", "wait-time-heading", "duplicates-heading"]);
    const overflow = await mobile.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    assert.equal(overflow, 0, "Mobile page scrolls horizontally");
    if (args.blockApi) {
      await mobile.getByTestId("api-status-badge").filter({ hasText: "Saved demo only" }).waitFor();
    }
    const mobileDemoStart = performance.now();
    await mobile.getByRole("button", { name: /Graffiti Removal/i }).tap();
    await mobile.getByRole("radio", { name: /#1 Graffiti Removal/i }).waitFor();
    await mobile.locator("#duplicates-heading").waitFor();
    const mobileDemoMs = performance.now() - mobileDemoStart;
    assert.ok(mobileDemoMs < 10000, `Mobile demo selection took ${mobileDemoMs.toFixed(1)} ms`);
    const link = await mobile.getByRole("link", { name: /Report to Philly 311/ }).getAttribute("href");
    assert.equal(link, "https://iframe.publicstuff.com/#?client_id=242");
    const answerBox = await mobile.getByRole("heading", { name: "What is it?" }).boundingBox();
    const map = mobile.locator(".map-shell");
    await map.locator("canvas").waitFor({ state: "visible" });
    await map.getByRole("button", { name: "Zoom in", exact: true }).waitFor();
    const mapBox = await map.boundingBox();
    assert.ok(answerBox && mapBox, "Missing mobile bounding boxes");
    assert.ok(
      answerBox.y < mapBox.y,
      `Expected mobile answer (${answerBox.y}) above map (${mapBox.y})`,
    );
    await mobile.close();

    assert.equal(consoleErrors.length, 0, `Page errors occurred: ${consoleErrors.join("; ")}`);

    const summary = {
      mode: args.expectMode,
      badge: badgeText?.trim(),
      first_card_ms: Number(firstCardMs.toFixed(2)),
      rounds: args.rounds,
      demo_click_ms: roundTimingsMs,
      saved_cases: savedCases,
      resident_inputs: residentInputs,
      accessibility,
      mobile_first_card_ms: Number(mobileFirstCardMs.toFixed(2)),
      mobile_demo_ms: Number(mobileDemoMs.toFixed(2)),
      mobile_horizontal_overflow_px: overflow,
      blocked_api_requests: blockedRequests,
      mobile_answer_y: Math.round(answerBox.y),
      mobile_map_y: Math.round(mapBox.y),
    };

    if (args.output) {
      fs.mkdirSync(path.dirname(args.output), { recursive: true });
      fs.writeFileSync(args.output, JSON.stringify(summary, null, 2) + "\n", "utf8");
    }
    console.log(JSON.stringify(summary, null, 2));
  } finally {
    await browser.close();
    if (server) {
      server.kill("SIGTERM");
    }
  }
}

run().catch((error) => {
  console.error(error);
  process.exit(1);
});
