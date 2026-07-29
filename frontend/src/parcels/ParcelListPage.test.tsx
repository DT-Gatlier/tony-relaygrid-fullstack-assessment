import { screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "../test/testUtils";
import { saveSession } from "../api/tokenStorage";
import { ParcelListPage } from "./ParcelListPage";
import * as endpoints from "../api/endpoints";

vi.mock("../api/endpoints");

const mockedListParcels = vi.mocked(endpoints.listParcels);

function loginAs(role: "MEMBER" | "ORG_ADMIN") {
  saveSession({ token: "fake-token", role, organizationId: "org-1" });
}

beforeEach(() => {
  localStorage.clear();
  vi.clearAllMocks();
});

describe("ParcelListPage", () => {
  it("renders a list of parcels returned by the API", async () => {
    loginAs("MEMBER");
    mockedListParcels.mockResolvedValue({
      items: [
        { id: "1", tracking_code: "ABC123", status: "IN_TRANSIT", description: null, created_at: "2026-01-01T00:00:00Z" },
      ],
      total: 1,
      page: 1,
      page_size: 10,
    });

    renderWithProviders(<ParcelListPage />);

    expect(await screen.findByText("ABC123")).toBeInTheDocument();
    expect(screen.getByText("In transit")).toBeInTheDocument();
  });

  it("shows a loading state before results arrive", async () => {
    loginAs("MEMBER");
    let resolvePromise: (v: Awaited<ReturnType<typeof endpoints.listParcels>>) => void = () => {};
    mockedListParcels.mockReturnValue(
      new Promise((resolve) => {
        resolvePromise = resolve;
      })
    );

    renderWithProviders(<ParcelListPage />);
    expect(screen.getByText("Loading parcels…")).toBeInTheDocument();

    resolvePromise({ items: [], total: 0, page: 1, page_size: 10 });
    await waitFor(() => expect(screen.queryByText("Loading parcels…")).not.toBeInTheDocument());
  });

  it("shows an empty state when there are no results", async () => {
    loginAs("MEMBER");
    mockedListParcels.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 });

    renderWithProviders(<ParcelListPage />);

    expect(await screen.findByText("No parcels match your search.")).toBeInTheDocument();
  });

  it("displays a structured API error", async () => {
    loginAs("MEMBER");
    mockedListParcels.mockRejectedValue({
      status: 500,
      code: "server_error",
      message: "The server had a problem handling this request.",
    });

    renderWithProviders(<ParcelListPage />);

    expect(
      await screen.findByText("The server had a problem handling this request.")
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
  });

  it("shows the create-parcel control for an ORG_ADMIN but not a MEMBER", async () => {
    mockedListParcels.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 10 });

    loginAs("ORG_ADMIN");
    const { unmount } = renderWithProviders(<ParcelListPage />);
    expect(await screen.findByText("+ New parcel")).toBeInTheDocument();
    unmount();

    localStorage.clear();
    loginAs("MEMBER");
    renderWithProviders(<ParcelListPage />);
    await screen.findByText("No parcels match your search.");
    expect(screen.queryByText("+ New parcel")).not.toBeInTheDocument();
  });
});
