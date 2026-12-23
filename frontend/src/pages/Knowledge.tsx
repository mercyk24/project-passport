import { type RecordSpec, Records } from "../components/Records";

const title = { name: "title", type: "text" } as const;
const description = { name: "description", type: "long" } as const;
const tasks: RecordSpec = {
  collection: "tasks",
  closed: ["done"],
  fields: [
    title,
    description,
    { name: "status", type: "choice", options: ["todo", "in_progress", "done"], initial: "todo" },
    { name: "priority", type: "choice", options: ["low", "medium", "high"], initial: "medium" },
    { name: "milestone_id", type: "link", from: "milestones" },
  ],
};
const issues: RecordSpec = {
  collection: "issues",
  closed: ["resolved"],
  fields: [
    title,
    { name: "kind", type: "choice", options: ["bug", "known_issue"], initial: "bug" },
    description,
    { name: "workaround", type: "long" },
    { name: "status", type: "choice", options: ["open", "in_progress", "resolved"], initial: "open" },
    { name: "severity", type: "choice", options: ["low", "medium", "high", "critical"], initial: "medium" },
  ],
};
const milestones: RecordSpec = {
  collection: "milestones",
  closed: ["completed"],
  fields: [
    title,
    description,
    { name: "due_date", type: "date" },
    { name: "status", type: "choice", options: ["open", "completed"], initial: "open" },
  ],
};
const decisions: RecordSpec = {
  collection: "decisions",
  fields: [
    title,
    { name: "context", type: "long" },
    { name: "decision", type: "long" },
    { name: "consequences", type: "long" },
    { name: "status", type: "choice", options: ["proposed", "accepted", "rejected", "superseded"], initial: "accepted" },
    { name: "decided_on", type: "date" },
    { name: "superseded_by_id", type: "link", from: "decisions" },
  ],
};
const notes: RecordSpec = { collection: "notes", fields: [title, { name: "body", type: "long" }] };

const page = (specs: RecordSpec[]) => () => (
  <div className="space-y-4">
    {specs.map((spec) => (
      <Records key={spec.collection} spec={spec} />
    ))}
  </div>
);
export const Tasks = page([tasks, issues, milestones]);
export const Decisions = page([decisions, notes]);
