import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import DiagnosisComplete from "./DiagnosisComplete";

const mockNavigate = jest.fn();
jest.mock("react-router-dom", () => ({
  ...jest.requireActual("react-router-dom"),
  useNavigate: () => mockNavigate,
}));

const renderPage = () =>
  render(
    <MemoryRouter>
      <DiagnosisComplete />
    </MemoryRouter>
  );

beforeEach(() => mockNavigate.mockClear());

// ─── Rendering ────────────────────────────────────────────────────────────────

describe("renders correctly", () => {
  test("shows Diagnosis Complete heading", () => {
    renderPage();
    expect(screen.getByText("Diagnosis Complete!")).toBeInTheDocument();
  });

  test("shows Treatment Summary section", () => {
    renderPage();
    expect(screen.getByText(/Treatment Summary/i)).toBeInTheDocument();
  });

  test("shows Dashboard and Next Consultation buttons", () => {
    renderPage();
    expect(screen.getByRole("button", { name: /Dashboard/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Next Consultation/i })).toBeInTheDocument();
  });

  test("shows action buttons — Download, Email, WhatsApp", () => {
    renderPage();
    expect(screen.getByText(/Download/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Email/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/WhatsApp/i)).toBeInTheDocument();
  });

  test("shows What's Next section", () => {
    renderPage();
    expect(screen.getByText(/What's Next/i)).toBeInTheDocument();
  });

  test("shows all three status cards", () => {
    renderPage();
    expect(screen.getAllByText(/Diagnosis/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Prescription/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Lab Orders/i)).toBeInTheDocument();
  });
});

// ─── Navigation ───────────────────────────────────────────────────────────────

describe("navigation", () => {
  test("Dashboard button navigates to /dashboard", () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /Dashboard/i }));
    expect(mockNavigate).toHaveBeenCalledWith("/dashboard");
  });

  test("Next Consultation button navigates to /90sdiagnosis", () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /Next Consultation/i }));
    expect(mockNavigate).toHaveBeenCalledWith("/90sdiagnosis");
  });
});
