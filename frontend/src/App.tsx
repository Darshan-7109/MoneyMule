
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import {
  ShieldCheck,
  LayoutDashboard,
  Search,
  Network,
  FileSearch,
  Settings,
  Bell,
  AlertTriangle,
  Activity,
  RefreshCw,
  ArrowLeft,
  ChevronRight,
  Plus,
  BookOpen,
  CircleHelp,
} from "lucide-react";

import {
  getInvestigations,
  getInvestigation,
  getAccountDetail,
  type Investigation,
} from "./api";

import "./App.css";

type Priority = "HIGH" | "MODERATE" | "LOW";

interface AccountSummary {
  account_id: string;
  risk: {
    score: number;
    priority: Priority;
    candidate_roles: string[];
    signal_families: string[];
    supporting_signals?: string[];
    requires_human_review: boolean;
    explanation?: string;
  };
}

interface InvestigationDetail {
  investigation_id: string;
  created_at: string;
  result: {
    schema_version: string;
    summary: Record<string, unknown>;
    accounts: AccountSummary[];
  };
}

interface Finding {
  evidence_family: string;
  title: string;
  observed_facts: string[];
  supporting_transaction_ids: string[];
  interpretation: string;
  limitations: string[];
}

interface Transaction {
  transaction_id: string;
  account_id: string;
  direction: string;
  counterparty: string;
  amount: string;
  currency: string;
  timestamp: string;
  channel: string;
  transaction_type: string;
}

interface TemporalSequence {
  incoming_transaction_id: string;
  outgoing_transaction_id: string;
  incoming_counterparty: string;
  outgoing_counterparty: string;
  incoming_amount: string;
  outgoing_amount: string;
  elapsed_minutes: number;
  window_minutes: number;
}

interface AccountEvidence {
  transactions: Transaction[];
  temporal_sequences: TemporalSequence[];
  graph_evidence: {
    incoming_counterparties: string[];
    outgoing_counterparties: string[];
    candidate_funnel: boolean;
    candidate_dispersal: boolean;
    candidate_intermediary: boolean;
  };
}

interface AccountDetail {
  account_id: string;
  risk: {
    account_id: string;
    score: number;
    priority: Priority;
    family_scores: [string, number][];
    signal_families: string[];
    supporting_signals: string[];
    anomaly_context: string;
    candidate_roles: string[];
    explanation: string;
    limitations: string[];
    requires_human_review: boolean;
  };
  explanation: {
    findings: Finding[];
    overall_summary: string;
    limitations: string[];
  };
  evidence: AccountEvidence;
}

function App() {
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [selectedInvestigation, setSelectedInvestigation] =
    useState<InvestigationDetail | null>(null);

  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");

  async function loadInvestigations() {
    setLoading(true);
    setError("");

    try {
      const data = await getInvestigations();
      setInvestigations(data.investigations);
    } catch {
      setError("Unable to load investigations. Check that FastAPI is running.");
    } finally {
      setLoading(false);
    }
  }

  async function openInvestigation(id: string) {
    setDetailLoading(true);
    setDetailError("");
    setSelectedInvestigation(null);

    try {
      const data = await getInvestigation(id);
      setSelectedInvestigation(data as InvestigationDetail);
    } catch {
      setDetailError("Unable to load investigation details.");
    } finally {
      setDetailLoading(false);
    }
  }

  function backToOverview() {
    setSelectedInvestigation(null);
    setDetailError("");
  }

  useEffect(() => {
    loadInvestigations();
  }, []);

  const totalAccounts = investigations.reduce(
    (sum, item) => sum + item.summary.total_accounts,
    0
  );

  const highCount = investigations.reduce(
    (sum, item) => sum + (item.summary.priority_counts.HIGH || 0),
    0
  );

  const moderateCount = investigations.reduce(
    (sum, item) => sum + (item.summary.priority_counts.MODERATE || 0),
    0
  );

  const lowCount = investigations.reduce(
    (sum, item) => sum + (item.summary.priority_counts.LOW || 0),
    0
  );

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <ShieldCheck size={28} />
          <span>MoneyMule</span>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          <a className="nav-item active">
            <LayoutDashboard /> Dashboard
          </a>
          <a className="nav-item">
            <Search /> Investigations
          </a>
          <a className="nav-item">
            <Plus /> Generate Investigation
          </a>
          <a className="nav-item">
            <BookOpen /> Methodology
          </a>
          <a className="nav-item">
            <CircleHelp /> Help &amp; Documentation
          </a>
        </nav>

        <div className="sidebar-bottom">
          <a className="nav-item">
            <Settings /> Settings
          </a>

          <div className="profile">
            <div className="avatar">MM</div>
            <div>
              <strong>Investigator</strong>
              <small>Financial Intelligence</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace /</span>
            <strong>
              {selectedInvestigation ? " Investigation" : " Overview"}
            </strong>
          </div>

          <button className="icon-button">
            <Bell size={19} />
          </button>
        </header>

        <section className="page-heading">
          <div>
            <p className="eyebrow">FINANCIAL INTELLIGENCE WORKSPACE</p>
            <h1>
              {selectedInvestigation
                ? `Investigation ${selectedInvestigation.investigation_id.slice(0, 8)}`
                : "Investigator Dashboard"}
            </h1>
            <p className="subtitle">
              {selectedInvestigation
                ? "Review analyzed accounts, risk indicators and supporting evidence."
                : "Manage investigations, examine transaction patterns and explore financial intelligence."}
            </p>
            {!selectedInvestigation && (
              <div className="capacity-indicator">
                <span>Investigation capacity</span>
                <strong>{investigations.length} / 3</strong>
                <div className="capacity-track">
                  <div className="capacity-fill" style={{ width: `${Math.min((investigations.length / 3) * 100, 100)}%` }} />
                </div>
              </div>
            )}
          </div>

          {!selectedInvestigation && (
            <button className="primary-button" onClick={loadInvestigations}>
              <RefreshCw size={15} /> Refresh Data
            </button>
          )}
        </section>

        {error && <div className="error-banner">{error}</div>}
        {detailError && <div className="error-banner">{detailError}</div>}

        {detailLoading && (
          <div className="panel">
            <p className="empty-state">Loading investigation details...</p>
          </div>
        )}

        {selectedInvestigation ? (
          <InvestigationDetails
            investigation={selectedInvestigation}
            onBack={backToOverview}
          />
        ) : !detailLoading ? (
          <>
            <section className="metrics">
              <Metric
                title="Investigations"
                value={loading ? "—" : String(investigations.length)}
                icon={<FileSearch />}
              />
              <Metric
                title="High Priority"
                value={loading ? "—" : String(highCount)}
                icon={<AlertTriangle />}
              />
              <Metric
                title="Accounts Analyzed"
                value={loading ? "—" : String(totalAccounts)}
                icon={<Activity />}
              />
              <Metric
                title="Moderate Priority"
                value={loading ? "—" : String(moderateCount)}
                icon={<ShieldCheck />}
              />
            </section>

            <section className="content-grid">
              <div className="panel investigations">
                <div className="panel-heading">
                  <div>
                    <h2>Recent Investigations</h2>
                    <p>Loaded from your MoneyMule API</p>
                  </div>
                  <span className="text-button">
                    {investigations.length} records
                  </span>
                </div>

                {loading ? (
                  <p className="empty-state">Loading investigations...</p>
                ) : investigations.length === 0 ? (
                  <div className="empty-investigations">
                    <div className="empty-icon"><ShieldCheck size={30} /></div>
                    <h2>Your workspace is ready</h2>
                    <p>There are no investigations in this workspace yet. Generate a synthetic investigation to explore transaction patterns, risk indicators, behavioral hypotheses and supporting evidence.</p>
                    <button className="primary-button" onClick={() => window.alert("Investigation generation will be connected to the backend next.")}>
                      <Plus size={16} /> Generate Investigation
                    </button>
                    <span className="capacity-note">You can have up to 3 active investigations.</span>
                  </div>
                ) : (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>INVESTIGATION</th>
                          <th>ACCOUNTS</th>
                          <th>PRIORITY BREAKDOWN</th>
                          <th>CREATED</th>
                        </tr>
                      </thead>

                      <tbody>
                        {investigations.map((item) => (
                          <tr
                            key={item.investigation_id}
                            className="clickable-row"
                            onClick={() =>
                              openInvestigation(item.investigation_id)
                            }
                          >
                            <td>
                              <strong>
                                {item.investigation_id.slice(0, 8)}
                                <ChevronRight
                                  size={14}
                                  className="row-chevron"
                                />
                              </strong>
                              <small>Investigation</small>
                            </td>

                            <td>{item.summary.total_accounts}</td>

                            <td>
                              <div className="priority-badges">
                                {item.summary.priority_counts.HIGH ? (
                                  <span className="risk high">
                                    {item.summary.priority_counts.HIGH} High
                                  </span>
                                ) : null}

                                {item.summary.priority_counts.MODERATE ? (
                                  <span className="risk medium">
                                    {item.summary.priority_counts.MODERATE} Moderate
                                  </span>
                                ) : null}

                                {item.summary.priority_counts.LOW ? (
                                  <span className="risk low">
                                    {item.summary.priority_counts.LOW} Low
                                  </span>
                                ) : null}
                              </div>
                            </td>

                            <td>
                              {new Date(item.created_at).toLocaleDateString()}
                              <small>
                                {new Date(item.created_at).toLocaleTimeString(
                                  [],
                                  {
                                    hour: "2-digit",
                                    minute: "2-digit",
                                  }
                                )}
                              </small>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              <div className="panel priority-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Priority Distribution</h2>
                    <p>Across investigation records</p>
                  </div>
                </div>

                <PriorityRow
                  color="red"
                  label="High Priority"
                  value={highCount}
                />
                <PriorityRow
                  color="amber"
                  label="Moderate"
                  value={moderateCount}
                />
                <PriorityRow
                  color="green"
                  label="Low Priority"
                  value={lowCount}
                />

                <div className="disclaimer">
                  Risk scores are investigation-priority heuristics, not
                  probabilities or findings of financial crime. Human review
                  is required.
                </div>
              </div>
            </section>
          </>
        ) : null}

        <footer>
          <span>
            <span className="live-dot" /> API CONNECTED
          </span>
          <span>MoneyMule Intelligence Platform</span>
        </footer>
      </main>
    </div>
  );
}

function InvestigationDetails({
  investigation,
  onBack,
}: {
  investigation: InvestigationDetail;
  onBack: () => void;
}) {
  const accounts = investigation.result.accounts || [];

  const [selectedAccount, setSelectedAccount] =
    useState<AccountDetail | null>(null);
  const [selectedAccountId, setSelectedAccountId] = useState("");
  const [accountLoading, setAccountLoading] = useState(false);
  const [accountError, setAccountError] = useState("");

  const priorityCount = (priority: string) =>
    accounts.filter((account) => account.risk.priority === priority).length;

  async function openAccount(accountId: string) {
    setSelectedAccountId(accountId);
    setSelectedAccount(null);
    setAccountLoading(true);
    setAccountError("");

    try {
      const response = await getAccountDetail(
        investigation.investigation_id,
        accountId
      );
      setSelectedAccount(response.account as AccountDetail);
    } catch {
      setAccountError(`Unable to load evidence for account ${accountId}.`);
    } finally {
      setAccountLoading(false);
    }
  }

  function closeAccount() {
    setSelectedAccountId("");
    setSelectedAccount(null);
    setAccountError("");
  }

  if (selectedAccountId) {
    return (
      <section className="investigation-detail">
        <button className="back-button" onClick={closeAccount}>
          <ArrowLeft size={16} />
          Back to analyzed accounts
        </button>

        {accountLoading && (
          <div className="panel">
            <p className="empty-state">Loading account evidence...</p>
          </div>
        )}

        {accountError && <div className="error-banner">{accountError}</div>}

        {selectedAccount && (
          <AccountInvestigation account={selectedAccount} />
        )}
      </section>
    );
  }

  return (
    <section className="investigation-detail">
      <button className="back-button" onClick={onBack}>
        <ArrowLeft size={16} />
        Back to overview
      </button>

      <div className="detail-summary panel">
        <div>
          <p className="eyebrow">INVESTIGATION DETAILS</p>
          <h2>{investigation.investigation_id}</h2>
          <p className="subtitle">
            Created {new Date(investigation.created_at).toLocaleString()}
          </p>
        </div>

        <div className="detail-stats">
          <Stat value={accounts.length} label="Accounts" />
          <Stat value={priorityCount("HIGH")} label="High" className="high-text" />
          <Stat
            value={priorityCount("MODERATE")}
            label="Moderate"
            className="moderate-text"
          />
          <Stat value={priorityCount("LOW")} label="Low" className="low-text" />
        </div>
      </div>

      <div className="panel account-panel">
        <div className="panel-heading">
          <div>
            <h2>Analyzed Accounts</h2>
            <p>Click an account to inspect its supporting evidence</p>
          </div>
          <span className="text-button">{accounts.length} accounts</span>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>ACCOUNT</th>
                <th>RISK SCORE</th>
                <th>PRIORITY</th>
                <th>CANDIDATE ROLES</th>
                <th>REVIEW</th>
              </tr>
            </thead>
            <tbody>
              {accounts.map((account) => (
                <tr
                  key={account.account_id}
                  className="clickable-row"
                  onClick={() => openAccount(account.account_id)}
                >
                  <td>
                    <strong>
                      {account.account_id}
                      <ChevronRight size={14} className="row-chevron" />
                    </strong>
                    <small>View account evidence</small>
                  </td>
                  <td>
                    <strong>{account.risk.score}</strong>
                    <small>Heuristic score</small>
                  </td>
                  <td>
                    <PriorityBadge priority={account.risk.priority} />
                  </td>
                  <td>
                    {account.risk.candidate_roles?.length
                      ? account.risk.candidate_roles.join(", ")
                      : "No candidate role"}
                  </td>
                  <td>
                    {account.risk.requires_human_review ? (
                      <span className="review-label">Review required</span>
                    ) : (
                      <span className="low-text">Routine</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="disclaimer">
          Scores are heuristic review-priority indicators, not probabilities
          or findings of financial crime. Candidate roles are hypotheses.
        </div>
      </div>
    </section>
  );
}

function AccountInvestigation({ account }: { account: AccountDetail }) {
  const { risk, explanation, evidence } = account;
  const graph = evidence.graph_evidence;

  const incomingTotal = evidence.transactions
    .filter((tx) => tx.direction === "incoming")
    .reduce((sum, tx) => sum + Number(tx.amount), 0);

  const outgoingTotal = evidence.transactions
    .filter((tx) => tx.direction === "outgoing")
    .reduce((sum, tx) => sum + Number(tx.amount), 0);

  return (
    <div className="investigation-detail">
      <div className="detail-summary panel">
        <div>
          <p className="eyebrow">ACCOUNT INVESTIGATION</p>
          <h2>{risk.account_id}</h2>
          <PriorityBadge priority={risk.priority} />
          <p className="subtitle">{risk.explanation}</p>
        </div>

        <div className="detail-stats">
          <Stat value={risk.score} label="Heuristic score" />
          <Stat value={evidence.transactions.length} label="Transactions" />
          <Stat value={graph.incoming_counterparties.length} label="Incoming parties" />
          <Stat value={graph.outgoing_counterparties.length} label="Outgoing parties" />
        </div>
      </div>

      <div className="metrics">
        <Metric
          title="Observed Incoming"
          value={`₹${incomingTotal.toLocaleString("en-IN")}`}
          icon={<Activity />}
        />
        <Metric
          title="Observed Outgoing"
          value={`₹${outgoingTotal.toLocaleString("en-IN")}`}
          icon={<Network />}
        />
        <Metric
          title="Temporal Pairs"
          value={String(evidence.temporal_sequences.length)}
          icon={<RefreshCw />}
        />
        <Metric
          title="Signal Families"
          value={String(risk.signal_families.length)}
          icon={<ShieldCheck />}
        />
      </div>

      <div className="panel">
        <div className="panel-heading">
          <div>
            <h2>Risk Contribution Breakdown</h2>
            <p>Heuristic family contributions</p>
          </div>
        </div>

        {risk.family_scores.map(([family, score]) => (
          <div className="priority-row" key={family}>
            <span className="dot amber" />
            <span>{family.replaceAll("_", " ")}</span>
            <strong>{score}</strong>
          </div>
        ))}
      </div>

      <div className="panel">
        <div className="panel-heading">
          <div>
            <h2>Behavioral Hypotheses</h2>
            <p>Candidate roles are not verified identities or findings</p>
          </div>
        </div>

        <div className="priority-badges">
          {risk.candidate_roles.map((role) => (
            <span className="risk medium" key={role}>
              {role}
            </span>
          ))}
        </div>

        <h3>Signal Families</h3>
        <div className="priority-badges">
          {risk.signal_families.map((family) => (
            <span className="risk low" key={family}>
              {family}
            </span>
          ))}
        </div>

        <h3>Supporting Signals</h3>
        <ul>
          {risk.supporting_signals.map((signal, index) => (
            <li key={index}>{signal}</li>
          ))}
        </ul>

        <p className="subtitle">{risk.anomaly_context}</p>
      </div>

      <div className="panel">
        <div className="panel-heading">
          <div>
            <h2>Evidence Findings</h2>
            <p>{explanation.overall_summary}</p>
          </div>
        </div>

        {explanation.findings.map((finding, index) => (
          <div className="finding-block" key={index}>
            <h3>{finding.title}</h3>
            <small>{finding.evidence_family.replaceAll("_", " ")}</small>

            <ul>
              {finding.observed_facts.map((fact, i) => (
                <li key={i}>{fact}</li>
              ))}
            </ul>

            <p>{finding.interpretation}</p>

            <strong>Limitations</strong>
            <ul>
              {finding.limitations.map((limitation, i) => (
                <li key={i}>{limitation}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <div className="panel account-panel">
        <div className="panel-heading">
          <div>
            <h2>Transaction History</h2>
            <p>Directly associated transaction records</p>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>TX ID</th>
                <th>DIRECTION</th>
                <th>COUNTERPARTY</th>
                <th>AMOUNT</th>
                <th>CHANNEL</th>
                <th>TIME</th>
              </tr>
            </thead>
            <tbody>
              {evidence.transactions.map((tx) => (
                <tr key={tx.transaction_id}>
                  <td>{tx.transaction_id}</td>
                  <td>{tx.direction}</td>
                  <td>{tx.counterparty}</td>
                  <td>{tx.currency} {Number(tx.amount).toLocaleString("en-IN")}</td>
                  <td>{tx.channel}</td>
                  <td>{new Date(tx.timestamp).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="panel">
        <div className="panel-heading">
          <div>
            <h2>Temporal Sequences</h2>
            <p>Incoming and outgoing transactions close in time</p>
          </div>
        </div>

        {evidence.temporal_sequences.length === 0 ? (
          <p className="empty-state">No temporal pairs reported.</p>
        ) : (
          evidence.temporal_sequences.map((sequence, index) => (
            <div className="priority-row temporal-row" key={index}>
              <span className="dot amber" />
              <span>
                {sequence.incoming_transaction_id} ({sequence.incoming_counterparty})
                {" → "}
                {sequence.outgoing_transaction_id} ({sequence.outgoing_counterparty})
              </span>
              <strong>{sequence.elapsed_minutes} min</strong>
            </div>
          ))
        )}

        <div className="disclaimer">
          Temporal proximity does not prove that the same funds moved between
          these transactions. Pairs may overlap and reuse transactions.
        </div>
      </div>

      <div className="panel">
        <div className="panel-heading">
          <div>
            <h2>Network Structure</h2>
            <p>Direct counterparties and descriptive graph indicators</p>
          </div>
        </div>

        <p>
          <strong>Incoming counterparties:</strong>{" "}
          {graph.incoming_counterparties.join(", ") || "None"}
        </p>
        <p>
          <strong>Outgoing counterparties:</strong>{" "}
          {graph.outgoing_counterparties.join(", ") || "None"}
        </p>

        <GraphFlag label="Candidate funnel" value={graph.candidate_funnel} />
        <GraphFlag label="Candidate dispersal" value={graph.candidate_dispersal} />
        <GraphFlag label="Candidate intermediary" value={graph.candidate_intermediary} />
      </div>

      <div className="panel">
        <div className="panel-heading">
          <div>
            <h2>Investigation Limitations</h2>
            <p>Context required before conclusions or action</p>
          </div>
        </div>

        <ul>
          {risk.limitations.map((limitation, i) => (
            <li key={`risk-${i}`}>{limitation}</li>
          ))}
          {explanation.limitations.map((limitation, i) => (
            <li key={`explanation-${i}`}>{limitation}</li>
          ))}
        </ul>

        <div className="disclaimer">
          Human review is required. The heuristic score is not a probability
          of financial crime and does not establish wrongdoing.
        </div>
      </div>
    </div>
  );
}

function PriorityBadge({ priority }: { priority: Priority }) {
  const className =
    priority === "HIGH" ? "high" : priority === "MODERATE" ? "medium" : "low";

  return <span className={`risk ${className}`}>{priority}</span>;
}

function GraphFlag({ label, value }: { label: string; value: boolean }) {
  return (
    <div className="priority-row">
      <span className={`dot ${value ? "amber" : "green"}`} />
      <span>{label}</span>
      <strong>{value ? "Candidate detected" : "Not detected"}</strong>
    </div>
  );
}

function Stat({
  value,
  label,
  className = "",
}: {
  value: string | number;
  label: string;
  className?: string;
}) {
  return (
    <div>
      <strong className={className}>{value}</strong>
      <span>{label}</span>
    </div>
  );
}

function Metric({
  title,
  value,
  icon,
}: {
  title: string;
  value: string;
  icon: ReactNode;
}) {
  return (
    <div className="metric-card">
      <div className="metric-top">
        <span>{title}</span>
        <span className="metric-icon">{icon}</span>
      </div>
      <h2>{value}</h2>
      <div className="metric-note">Live investigation data</div>
    </div>
  );
}

function PriorityRow({
  color,
  label,
  value,
}: {
  color: string;
  label: string;
  value: number;
}) {
  return (
    <div className="priority-row">
      <span className={`dot ${color}`} />
      {label}
      <strong>{value}</strong>
    </div>
  );
}

export default App;