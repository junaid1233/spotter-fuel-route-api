import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { JSDOM } from "jsdom";
import { describe, expect, it } from "vitest";

import {
  CITY_COORDINATES,
  escapeHtml,
} from "../../fuel/static/fuel/demo_map_utils.js";

const templatePath = resolve("fuel/templates/fuel/demo_map.html");
const template = readFileSync(templatePath, "utf8");
const document = new JSDOM(template).window.document;

describe("demo map utilities", () => {
  it("escapes provider content before rendering it as HTML", () => {
    expect(escapeHtml(`<b class="x">O'Reilly & Co.</b>`)).toBe(
      "&lt;b class=&quot;x&quot;&gt;O&#039;Reilly &amp; Co.&lt;/b&gt;",
    );
    expect(escapeHtml(null)).toBe("");
  });

  it("provides coordinates for every selectable city", () => {
    for (const selectId of ["start", "finish"]) {
      const values = [...document.querySelector(`#${selectId}`).options]
        .map((option) => option.value)
        .filter(Boolean);

      expect(values).toEqual(Object.keys(CITY_COORDINATES));
    }
  });

  it("keeps the expected default route and reset action", () => {
    expect(document.querySelector("#start").value).toBe("Chicago, IL");
    expect(document.querySelector("#finish").value).toBe("Denver, CO");
    expect(document.querySelector("#clear-route").textContent).toContain("plan another");
  });
});
