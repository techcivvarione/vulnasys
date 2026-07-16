import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import Login from "./Login";
import api from "../api/client";

jest.mock("../api/client");

// Regression test for audit Section 6.1 / 8: login must send credentials
// in the JSON request body, never as URL query parameters (which end up
// in access logs, proxy logs, and browser history).
describe("Login", () => {
  beforeEach(() => {
    jest.resetAllMocks();
  });

  it("submits credentials as a JSON body, not query parameters", async () => {
    api.post.mockResolvedValueOnce({ data: { message: "Login successful", must_set_password: false } });
    api.get.mockResolvedValueOnce({ data: { id: 1, must_set_password: false } });

    const setUser = jest.fn();

    render(
      <MemoryRouter>
        <Login setUser={setUser} />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText(/email/i), {
      target: { value: "admin@civvarione.com" },
    });
    fireEvent.change(screen.getByPlaceholderText(/password/i), {
      target: { value: "correct-horse-battery-staple" },
    });
    fireEvent.click(screen.getByRole("button", { name: /login/i }));

    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));

    // The critical assertion: exactly one argument after the URL (a JSON
    // body), and it is NOT sent via a `params` config option (which is
    // how the old, vulnerable implementation put credentials in the
    // query string).
    const [url, body, config] = api.post.mock.calls[0];
    expect(url).toBe("/auth/login");
    expect(body).toEqual({
      email: "admin@civvarione.com",
      password: "correct-horse-battery-staple",
    });
    expect(config?.params).toBeUndefined();
  });

  it("shows an inline error instead of a blocking alert() on failed login", async () => {
    api.post.mockRejectedValueOnce({ response: { status: 401 } });
    window.alert = jest.fn();

    render(
      <MemoryRouter>
        <Login setUser={jest.fn()} />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText(/email/i), {
      target: { value: "admin@civvarione.com" },
    });
    fireEvent.change(screen.getByPlaceholderText(/password/i), {
      target: { value: "wrong" },
    });
    fireEvent.click(screen.getByRole("button", { name: /login/i }));

    await screen.findByText(/invalid email or password/i);
    expect(window.alert).not.toHaveBeenCalled();
  });
});
