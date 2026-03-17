import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import ContinueDiagnosis from "./ContinueDiagnosis";

const mockNavigate = jest.fn();
jest.mock("react-router-dom", () => ({
  ...jest.requireActual("react-router-dom"),
  useNavigate: () => mockNavigate,
}));

const renderPage = () =>
  render(
    <MemoryRouter>
      <ContinueDiagnosis />
    </MemoryRouter>
  );

beforeEach(() => mockNavigate.mockClear());

// ─── Rendering ────────────────────────────────────────────────────────────────

describe("renders correctly", () => {
  test("shows Prescription Review heading", () => {
    renderPage();
    expect(screen.getByText("Prescription Review")).toBeInTheDocument();
  });

  test("shows Print and Download PDF buttons", () => {
    renderPage();
    expect(screen.getByRole("button", { name: /Print/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Download PDF/i })).toBeInTheDocument();
  });

  test("shows Submit button", () => {
    renderPage();
    expect(screen.getByRole("button", { name: /Submit/i })).toBeInTheDocument();
  });

  test("shows patient and doctor info", () => {
    renderPage();
    expect(screen.getByText("Rajesh Kumar")).toBeInTheDocument();
    expect(screen.getByText("Dr. Sarah Johnson")).toBeInTheDocument();
  });

  test("shows prescription drug entry", () => {
    renderPage();
    expect(screen.getByText(/Paracetamol/i)).toBeInTheDocument();
  });

  test("shows Send Prescription panel with three send options", () => {
    renderPage();
    expect(screen.getByText(/Send to Pharmacy/i)).toBeInTheDocument();
    expect(screen.getByText(/Email to Patient/i)).toBeInTheDocument();
    expect(screen.getByText(/SMS to Patient/i)).toBeInTheDocument();
  });

  test("shows Summary panel with ready-to-send status", () => {
    renderPage();
    expect(screen.getByText(/Ready to send/i)).toBeInTheDocument();
  });

  test("shows Quick Actions panel", () => {
    renderPage();
    expect(screen.getByText(/Schedule Follow-up/i)).toBeInTheDocument();
    expect(screen.getByText(/Add to Records/i)).toBeInTheDocument();
  });
});

// ─── Navigation ───────────────────────────────────────────────────────────────

describe("navigation", () => {
  test("Submit navigates to /diagnosis-complete", () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /Submit/i }));
    expect(mockNavigate).toHaveBeenCalledWith("/diagnosis-complete");
  });

  test("Back to Diagnosis navigates back", () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /Back to Diagnosis/i }));
    expect(mockNavigate).toHaveBeenCalledWith(-1);
  });
});
