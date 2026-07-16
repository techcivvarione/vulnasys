import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import Sidebar from "./Sidebar";
import useAuth from "../auth/useAuth";

jest.mock("../auth/useAuth");

// Regression test for audit Section 3.2 / 8.1: /auth/me used to return
// `role` as an object ({ id, name }) while /auth/admin/users returned it
// as a plain string, and Sidebar's admin check (`user?.role === "Admin"`)
// assumed the string shape. Since both endpoints now agree on the string
// shape, this check should work correctly for both Admins and non-Admins.
describe("Sidebar admin link visibility", () => {
  it("shows User Management for an Admin", () => {
    useAuth.mockReturnValue({ user: { role: "Admin" } });

    render(
      <MemoryRouter>
        <Sidebar />
      </MemoryRouter>
    );

    expect(screen.getByText(/user management/i)).toBeInTheDocument();
  });

  it("hides User Management for a non-Admin", () => {
    useAuth.mockReturnValue({ user: { role: "Analyst" } });

    render(
      <MemoryRouter>
        <Sidebar />
      </MemoryRouter>
    );

    expect(screen.queryByText(/user management/i)).not.toBeInTheDocument();
  });
});
