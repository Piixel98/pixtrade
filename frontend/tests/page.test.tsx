import { render, screen } from "@testing-library/react";
import React from "react";

import Page from "@/app/page";

describe("home page", () => {
  it("renders the trading operations console", () => {
    render(<Page />);

    expect(screen.getByText(/Forex trading operations console/i)).toBeInTheDocument();
  });
});
