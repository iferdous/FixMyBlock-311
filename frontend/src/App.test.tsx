import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";

import { App } from "./App";

test("renders the project heading", () => {
  expect(renderToStaticMarkup(<App />)).toContain("<h1>FixMyBlock Philly</h1>");
});
