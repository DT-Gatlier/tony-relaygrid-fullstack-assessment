// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { App } from "./App";


describe("App", () => {
  it("renders the starter assessment page", () => {
    render(<App />);

    expect(
      screen.getByRole("heading", { name: "RelayGrid" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/starter page is intentionally minimal/i)).toBeInTheDocument();
  });
});
