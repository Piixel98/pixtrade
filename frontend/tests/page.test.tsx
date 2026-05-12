import { render, screen } from "@testing-library/react";
import React from "react";

import { Providers } from "@/app/providers";
import Page from "@/app/page";

describe("home page", () => {
  it("renders the trading operations console", () => {
    render(
      <Providers>
        <Page />
      </Providers>,
    );

    expect(screen.getByText(/Trading Operations/i)).toBeInTheDocument();
  });
});
