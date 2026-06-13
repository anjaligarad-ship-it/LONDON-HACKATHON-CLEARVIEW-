import { CopilotKit } from "@copilotkit/react-core";
import "@copilotkit/react-ui/styles.css";
import { FounderApp } from "./Components/FounderApp";

export default function Home() {
  return (
    <CopilotKit runtimeUrl="api/copilotkit" agent="FOUNDER_APP">
      <FounderApp />
    </CopilotKit>
  );
}
