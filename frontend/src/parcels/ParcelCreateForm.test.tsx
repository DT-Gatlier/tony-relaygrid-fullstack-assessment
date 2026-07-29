import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { render } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ParcelCreateForm } from "./ParcelCreateForm";
import * as endpoints from "../api/endpoints";

vi.mock("../api/endpoints");
const mockedCreateParcel = vi.mocked(endpoints.createParcel);

beforeEach(() => {
  vi.clearAllMocks();
});

describe("ParcelCreateForm", () => {
  it("shows a validation error when tracking code is empty", async () => {
    const user = userEvent.setup();
    render(<ParcelCreateForm onCreated={vi.fn()} onCancel={vi.fn()} />);

    await user.click(screen.getByRole("button", { name: "Create parcel" }));

    expect(await screen.findByText("Tracking code is required.")).toBeInTheDocument();
    expect(mockedCreateParcel).not.toHaveBeenCalled();
  });

  it("submits and calls onCreated with the new parcel on success", async () => {
    const onCreated = vi.fn();
    mockedCreateParcel.mockResolvedValue({
      id: "1",
      tracking_code: "NEW001",
      status: "CREATED",
      description: null,
      created_at: "2026-01-01T00:00:00Z",
    });

    const user = userEvent.setup();
    render(<ParcelCreateForm onCreated={onCreated} onCancel={vi.fn()} />);

    await user.type(screen.getByLabelText("Tracking code"), "NEW001");
    await user.click(screen.getByRole("button", { name: "Create parcel" }));

    await waitFor(() => expect(onCreated).toHaveBeenCalledWith(expect.objectContaining({ tracking_code: "NEW001" })));
  });

  it("shows a friendly message for a duplicate tracking code (409)", async () => {
    mockedCreateParcel.mockRejectedValue({ status: 409, code: "conflict", message: "conflict" });

    const user = userEvent.setup();
    render(<ParcelCreateForm onCreated={vi.fn()} onCancel={vi.fn()} />);

    await user.type(screen.getByLabelText("Tracking code"), "DUPE001");
    await user.click(screen.getByRole("button", { name: "Create parcel" }));

    expect(
      await screen.findByText("A parcel with this tracking code already exists.")
    ).toBeInTheDocument();
  });
});
