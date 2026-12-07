// What the coding agent's hook in .claude/settings.json decides, kept apart from
// reading the agent's message and answering it, so that it can be tested.

const FILE_REASON = ".env holds this computer's own keys, so only the user changes it. Ask them to make the change.";
const COMMAND_REASON =
  "This command names .env, which holds this computer's own keys, so only the user changes it. A command can " +
  "change a file in too many ways to tell a read from a write, so any command that names .env is stopped. " +
  "If you need something from it or in it, ask the user.";

// .env as a name of its own, not part of a longer one such as .env.example or .venv.
const NAMES_ENV = /(?<![\w.-])\.env(?![\w.-])/i;

/** True for a file called .env in any folder. macOS and Windows ignore case, so .ENV is the same file. */
export function isEnvFile(filePath) {
  return filePath.split(/[\\/]/).pop().toLowerCase() === ".env";
}

function envGuardReason(toolName, toolInput) {
  if (toolName === "Bash" || toolName === "PowerShell") {
    return NAMES_ENV.test(toolInput.command ?? "") ? COMMAND_REASON : null;
  }
  const filePath = toolInput.file_path ?? toolInput.notebook_path;
  return typeof filePath === "string" && isEnvFile(filePath) ? FILE_REASON : null;
}

/** The PreToolUse hook's answer to a tool call: null lets it go ahead. */
export function envGuardReply({ tool_name: toolName, tool_input: toolInput = {} }) {
  const reason = envGuardReason(toolName, toolInput);
  if (!reason) return null;
  return {
    hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: reason },
  };
}
