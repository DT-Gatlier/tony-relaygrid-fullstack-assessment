import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { WarehouseSimulatorPage } from "./WarehouseSimulatorPage";
import * as endpoints from "../api/endpoints";

vi.mock("../api/endpoints");
const mockedIngest = vi.mocked(endpoints.ingestParcelEvent);

beforeEach(() => {
  vi.clearAllMocks();
});

async function fillAndSubmit(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText("Warehouse client API key"), "rg_test_key");
  await user.type(screen.getByLabelText("Parcel tracking code"), "ABC123");
  await user.type(screen.getByLabelText("Event ID (idempotency key)"), "wh-001");
  await user.click(screen.getByRole("button", { name: "Send event" }));
}

describe("WarehouseSimulatorPage", () => {
  it("shows 'Newly accepted' for a first-time event", async () => {
    mockedIngest.mockResolvedValue({
      submission_id: "sub-1",
      outcome: "accepted",
      parcel_event_id: "evt-1",
      event_type: "arrived_at_hub",
      occurred_at: "2026-01-01T00:00:00Z",
      location_code: null,
    });

    const user = userEvent.setup();
    render(<WarehouseSimulatorPage />);
    await fillAndSubmit(user);

    expect(await screen.findByText("Newly accepted")).toBeInTheDocument();
  });

  it("shows 'Idempotent retry' when the API reports a duplicate", async () => {
    mockedIngest.mockResolvedValue({
      submission_id: "sub-1",
      outcome: "duplicate",
      parcel_event_id: "evt-1",
      event_type: "arrived_at_hub",
      occurred_at: "2026-01-01T00:00:00Z",
      location_code: null,
    });

    const user = userEvent.setup();
    render(<WarehouseSimulatorPage />);
    await fillAndSubmit(user);

    expect(await screen.findByText("Idempotent retry")).toBeInTheDocument();
  });

  it("requires the required fields before submitting", async () => {
    const user = userEvent.setup();
    render(<WarehouseSimulatorPage />);

    await user.click(screen.getByRole("button", { name: "Send event" }));

    expect(
      await screen.findByText("API key, tracking code, and event ID are all required.")
    ).toBeInTheDocument();
    expect(mockedIngest).not.toHaveBeenCalled();
  });
});
