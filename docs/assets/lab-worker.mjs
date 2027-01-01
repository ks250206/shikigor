import { simulate_with } from "./shiki.mjs";
import { parseSnapshot } from "./lab-engine.mjs";
self.onmessage = ({ data: { input, format, entry, actions, inputs, selection = -2 } }) => {
  try {
    self.postMessage(
      parseSnapshot(simulate_with(input, format, entry, actions, inputs, selection)),
    );
  } catch (e) {
    self.postMessage({ error: e.message });
  }
};
