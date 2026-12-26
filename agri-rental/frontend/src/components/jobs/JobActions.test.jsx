import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";

import JobActions from "./JobActions";

vi.mock("../../api", () => ({
  acceptJob: vi.fn(),
  startJob: vi.fn(),
  recordReadings: vi.fn(),
  uploadCompletionPhoto: vi.fn(),
  reportJobDelay: vi.fn(),
  confirmFarmer: vi.fn(),
  completeJob: vi.fn(),
}));

test("start job sends the entered hour meter", async () => {
  const { startJob } = await import("../../api");
  startJob.mockResolvedValue({ id: "job-1", status: "in_progress" });
  const onUpdated = vi.fn();
  const user = userEvent.setup();
  render(
    <MemoryRouter>
      <JobActions
        token="test-token"
        job={{ id: "job-1", status: "scheduled" }}
        onUpdated={onUpdated}
      />
    </MemoryRouter>,
  );

  await user.type(screen.getByLabelText(/start hour meter/i), "1200");
  await user.click(screen.getByRole("button", { name: /start job/i }));

  expect(startJob).toHaveBeenCalledWith("test-token", "job-1", 1200);
});
