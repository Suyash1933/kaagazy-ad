import React from "react";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import NinetysDiagnosis from "./NinetysDiagnosis";

const mockNavigate = jest.fn();
jest.mock("react-router-dom", () => ({
  ...jest.requireActual("react-router-dom"),
  useNavigate: () => mockNavigate,
}));

const renderPage = () =>
  render(
    <MemoryRouter>
      <NinetysDiagnosis />
    </MemoryRouter>
  );

beforeEach(() => {
  mockNavigate.mockClear();
  jest.useFakeTimers();
});

afterEach(() => {
  jest.runOnlyPendingTimers();
  jest.useRealTimers();
});

// ─── Rendering ────────────────────────────────────────────────────────────────

describe("renders core sections", () => {
  test("shows Chief Complaint panel", () => {
    renderPage();
    expect(screen.getByText(/Chief Complaint & Symptoms/i)).toBeInTheDocument();
  });

  test("shows AI Diagnostic Suggestions panel", () => {
    renderPage();
    expect(screen.getByText(/AI Diagnostic Suggestions/i)).toBeInTheDocument();
  });

  test("shows Prescriptions section", () => {
    renderPage();
    expect(screen.getAllByText(/Prescription/i).length).toBeGreaterThan(0);
  });

  test("shows Lab Tests section", () => {
    renderPage();
    expect(screen.getByText("Lab Tests")).toBeInTheDocument();
  });

  test("shows Follow-Up section", () => {
    renderPage();
    expect(screen.getByText("Follow-Up")).toBeInTheDocument();
  });

  test("shows both AI Scribe buttons", () => {
    renderPage();
    const scribeBtns = screen.getAllByRole("button", { name: /AI Scribe/i });
    expect(scribeBtns.length).toBeGreaterThanOrEqual(2);
  });
});

// ─── AI Scribe modal ──────────────────────────────────────────────────────────

describe("AI Scribe modal", () => {
  test("modal is not visible on initial render", () => {
    renderPage();
    expect(screen.queryByText("AI Scribe Assistant")).not.toBeInTheDocument();
  });

  test("clicking AI Scribe button opens the modal", () => {
    renderPage();
    const [firstBtn] = screen.getAllByRole("button", { name: /AI Scribe/i });
    fireEvent.click(firstBtn);
    expect(screen.getByText("AI Scribe Assistant")).toBeInTheDocument();
  });

  test("clicking backdrop closes the modal", () => {
    renderPage();
    fireEvent.click(screen.getAllByRole("button", { name: /AI Scribe/i })[0]);
    expect(screen.getByText("AI Scribe Assistant")).toBeInTheDocument();
    // backdrop is the fixed overlay — first child of portal
    const overlay = screen.getByText("AI Scribe Assistant").closest(".fixed");
    fireEvent.click(overlay!);
    expect(screen.queryByText("AI Scribe Assistant")).not.toBeInTheDocument();
  });

  test("clicking X button closes the modal", () => {
    renderPage();
    fireEvent.click(screen.getAllByRole("button", { name: /AI Scribe/i })[0]);
    // X button has no accessible name — it's the only button inside the header with an SVG
    const closeBtn = screen.getByText("AI Scribe Assistant")
      .closest(".bg-white")!
      .querySelector("button:last-of-type") as HTMLElement;
    fireEvent.click(closeBtn);
    expect(screen.queryByText("AI Scribe Assistant")).not.toBeInTheDocument();
  });

  test("Choose Audio File advances to file-selected state", () => {
    renderPage();
    fireEvent.click(screen.getAllByRole("button", { name: /AI Scribe/i })[0]);
    fireEvent.click(screen.getByRole("button", { name: /Choose Audio File/i }));
    expect(screen.getByText(/consultation_recording\.mp3/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Transcribe Now/i })).toBeInTheDocument();
  });

  test("Transcribe Now advances to transcribing then done", async () => {
    renderPage();
    fireEvent.click(screen.getAllByRole("button", { name: /AI Scribe/i })[0]);
    fireEvent.click(screen.getByRole("button", { name: /Choose Audio File/i }));
    fireEvent.click(screen.getByRole("button", { name: /Transcribe Now/i }));
    expect(screen.getByText(/Transcribing audio/i)).toBeInTheDocument();

    await act(async () => {
      jest.advanceTimersByTime(2000);
    });
    expect(screen.getByText(/Transcription Complete/i)).toBeInTheDocument();
  });

  test("Apply to SOAP Note navigates to /soap-diagnosis-pad", async () => {
    renderPage();
    fireEvent.click(screen.getAllByRole("button", { name: /AI Scribe/i })[0]);
    fireEvent.click(screen.getByRole("button", { name: /Choose Audio File/i }));
    fireEvent.click(screen.getByRole("button", { name: /Transcribe Now/i }));

    await act(async () => {
      jest.advanceTimersByTime(2000);
    });

    fireEvent.click(screen.getByRole("button", { name: /Apply to SOAP Note/i }));
    expect(mockNavigate).toHaveBeenCalledWith("/soap-diagnosis-pad");
  });

  test("Choose a different file returns to idle", () => {
    renderPage();
    fireEvent.click(screen.getAllByRole("button", { name: /AI Scribe/i })[0]);
    fireEvent.click(screen.getByRole("button", { name: /Choose Audio File/i }));
    fireEvent.click(screen.getByRole("button", { name: /Choose a different file/i }));
    expect(screen.getByRole("button", { name: /Choose Audio File/i })).toBeInTheDocument();
  });
});

// ─── Save draft ───────────────────────────────────────────────────────────────

describe("save draft", () => {
  test("Save Draft button is present", () => {
    renderPage();
    expect(screen.getByRole("button", { name: /Save Draft/i })).toBeInTheDocument();
  });

  test("clicking Save Draft shows Saved! then reverts", async () => {
    renderPage();
    fireEvent.click(screen.getByRole("button", { name: /Save Draft/i }));
    expect(screen.getByText("Saved!")).toBeInTheDocument();
    await act(async () => {
      jest.advanceTimersByTime(2000);
    });
    expect(screen.getByRole("button", { name: /Save Draft/i })).toBeInTheDocument();
  });
});
