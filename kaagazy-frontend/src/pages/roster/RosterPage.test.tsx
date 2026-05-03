import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import RosterPage from "./RosterPage";

const renderPage = () =>
  render(
    <MemoryRouter>
      <RosterPage />
    </MemoryRouter>
  );

// ─── Rendering ────────────────────────────────────────────────────────────────

describe("renders correctly", () => {
  test("shows Doctors count header", () => {
    renderPage();
    expect(screen.getByText(/Doctors \(5\)/i)).toBeInTheDocument();
  });

  test("renders all 5 doctor cards", () => {
    renderPage();
    expect(screen.getByText("Dr. Rajesh Kumar")).toBeInTheDocument();
    expect(screen.getByText("Dr. Priya Sharma")).toBeInTheDocument();
    expect(screen.getByText("Dr. Amit Patel")).toBeInTheDocument();
    expect(screen.getByText("Dr. Sarah Johnson")).toBeInTheDocument();
    expect(screen.getByText("Dr. Mohammed Ali")).toBeInTheDocument();
  });

  test("shows Present and On Leave status badges", () => {
    renderPage();
    const presentBadges = screen.getAllByText("Present");
    const leaveBadges = screen.getAllByText("On Leave");
    expect(presentBadges.length).toBeGreaterThan(0);
    expect(leaveBadges.length).toBeGreaterThan(0);
  });

  test("shows calendar with month header", () => {
    renderPage();
    expect(screen.getByText(/December 2024/i)).toBeInTheDocument();
  });

  test("shows all 7 day columns", () => {
    renderPage();
    ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].forEach((day) => {
      expect(screen.getByText(day)).toBeInTheDocument();
    });
  });

  test("shows + add button on panel divider", () => {
    renderPage();
    expect(screen.getByRole("button", { name: "+" })).toBeInTheDocument();
  });

  test("modal is not visible on initial render", () => {
    renderPage();
    expect(screen.queryByText("AI Scribe Assistant")).not.toBeInTheDocument();
    expect(screen.queryByText(/Rating/i)).not.toBeInTheDocument();
  });
});

// ─── Doctor modal ─────────────────────────────────────────────────────────────

describe("doctor modal", () => {
  test("clicking a doctor card opens the modal", () => {
    renderPage();
    fireEvent.click(screen.getByText("Dr. Priya Sharma").closest("button")!);
    expect(screen.getAllByText("Neurologist").length).toBeGreaterThan(0);
    expect(screen.getByText("Rating")).toBeInTheDocument();
    expect(screen.getByText("Today's Patients")).toBeInTheDocument();
  });

  test("modal shows correct doctor details", () => {
    renderPage();
    fireEvent.click(screen.getByText("Dr. Rajesh Kumar").closest("button")!);
    expect(screen.getAllByText("Cardiologist").length).toBeGreaterThan(0);
    expect(screen.getByText("MBBS, MD (Cardiology)")).toBeInTheDocument();
  });

  test("clicking backdrop closes the modal", () => {
    renderPage();
    fireEvent.click(screen.getByText("Dr. Priya Sharma").closest("button")!);
    expect(screen.getByText("Rating")).toBeInTheDocument();

    const overlay = document.querySelector(".fixed.inset-0") as HTMLElement;
    fireEvent.click(overlay);
    expect(screen.queryByText("Rating")).not.toBeInTheDocument();
  });

  test("modal shows Roster and Edit buttons", () => {
    renderPage();
    fireEvent.click(screen.getByText("Dr. Priya Sharma").closest("button")!);
    expect(screen.getByRole("button", { name: /Roster/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Edit/i })).toBeInTheDocument();
  });

  test("modal shows professional details", () => {
    renderPage();
    fireEvent.click(screen.getByText("Dr. Priya Sharma").closest("button")!);
    expect(screen.getByText("Professional Details")).toBeInTheDocument();
    expect(screen.getByText("Contact Information")).toBeInTheDocument();
  });

  test("active doctor card is highlighted while modal is open", () => {
    renderPage();
    const card = screen.getByText("Dr. Priya Sharma").closest("button")!;
    fireEvent.click(card);
    expect(card.className).toMatch(/border-cyan-400/);
  });

  test("highlight is removed after closing modal", () => {
    renderPage();
    const card = screen.getByText("Dr. Priya Sharma").closest("button")!;
    fireEvent.click(card);

    const overlay = document.querySelector(".fixed.inset-0") as HTMLElement;
    fireEvent.click(overlay);
    expect(card.className).not.toMatch(/border-cyan-400/);
  });

  test("opening a different doctor closes the previous modal", () => {
    renderPage();
    fireEvent.click(screen.getByText("Dr. Rajesh Kumar").closest("button")!);
    expect(screen.getByText("MBBS, MD (Cardiology)")).toBeInTheDocument();

    fireEvent.click(screen.getByText("Dr. Sarah Johnson").closest("button")!);
    expect(screen.getByText("MBBS, MD (Pediatrics)")).toBeInTheDocument();
    expect(screen.queryByText("MBBS, MD (Cardiology)")).not.toBeInTheDocument();
  });
});
