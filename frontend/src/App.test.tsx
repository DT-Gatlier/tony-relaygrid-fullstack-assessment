import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import * as endpoints from "./api/endpoints";

vi.mock("./api/endpoints");
const mockedLogin = vi.mocked(endpoints.login);
const mockedListParcels = vi.mocked(endpoints.listParcels);

beforeEach(() => {
  localStorage.clear();
  vi.clearAllMocks();
});

describe("full flow: sign in then view the parcel dashboard", () => {
  it("lets a member log in and see their organization's parcels", async () => {
    mockedLogin.mockResolvedValue({
      access_token: "fake-token",
      token_type: "bearer",
      role: "MEMBER",
      organization_id: "org-1",
    });
    mockedListParcels.mockResolvedValue({
      items: [
        {
          id: "1",
          tracking_code: "FLOW001",
          status: "IN_TRANSIT",
          description: "End-to-end test parcel",
          created_at: "2026-01-01T00:00:00Z",
        },
      ],
      total: 1,
      page: 1,
      page_size: 10,
    });

    const user = userEvent.setup();
    render(<App />);

    expect(await screen.findByText("Sign in to your operations dashboard")).toBeInTheDocument();

    await user.type(screen.getByLabelText("Email"), "member@acme.test");
    await user.type(screen.getByLabelText("Password"), "correct-password");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("FLOW001")).toBeInTheDocument();
    expect(mockedLogin).toHaveBeenCalledWith({
      email: "member@acme.test",
      password: "correct-password",
    });

    expect(screen.queryByText("+ New parcel")).not.toBeInTheDocument();
  });
});
