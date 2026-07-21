import { expect, test } from "@playwright/test";

const routeResponse = {
  distance_miles: 462.4,
  total_fuel_cost_usd: 82.35,
  route: {
    geometry: {
      coordinates: [
        [-74.006, 40.7128],
        [-81.6944, 41.4993],
      ],
    },
  },
  start: { label: "New York, NY" },
  finish: { label: "Cleveland, OH" },
  fuel_stops: [
    {
      name: "Test Fuel Stop",
      city: "Scranton",
      state: "PA",
      location: { lat: 41.4089, lng: -75.6624 },
      price_per_gallon: 3.199,
      gallons: 12.5,
      cost_usd: 39.99,
    },
  ],
};

test("plans and clears a route from the product UI", async ({ page }) => {
  await page.route("**/api/v1/route/**", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(routeResponse) }),
  );
  await page.goto("/demo/");

  await page.getByLabel("Starting point", { exact: true }).selectOption("New York, NY");
  await page.getByLabel("Destination", { exact: true }).selectOption("Cleveland, OH");
  await page.getByRole("button", { name: "Plan my fuel stops" }).click();

  await expect(page.getByRole("heading", { name: "Trip overview" })).toBeVisible();
  await expect(page.getByText("462.4 mi")).toBeVisible();
  await expect(page.getByText("$82.35")).toBeVisible();
  await expect(page.getByText("Test Fuel Stop")).toBeVisible();

  await page.getByRole("button", { name: "Clear route & plan another" }).click();

  await expect(page.getByLabel("Starting point", { exact: true })).toHaveValue("");
  await expect(page.getByLabel("Destination", { exact: true })).toHaveValue("");
  await expect(page.getByRole("heading", { name: "Trip overview" })).toHaveCount(0);
});
