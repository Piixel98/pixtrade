# Pixtrade Architecture

Pixtrade uses ports and adapters. Domain objects know nothing about FastAPI, SQLAlchemy, brokers, or React. Application services orchestrate domain behavior. Infrastructure adapters implement broker, storage, and market data details.

```mermaid
flowchart LR
  UI[Next.js Dashboard] --> API[FastAPI]
  CLI[Typer CLI] --> APP[Application Services]
  API --> APP
  APP --> DOMAIN[Domain Model]
  APP --> PORTS[Ports]
  PORTS --> DB[(PostgreSQL)]
  PORTS --> BROKERS[OANDA / IBKR / MT5 / Paper]
  PORTS --> DATA[CSV / Parquet / Broker Data]
```

