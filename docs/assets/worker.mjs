import {exchange} from "./shiki.mjs";

self.onmessage = ({data: {input, binary}}) => {
  try {
    const result = exchange(input, binary);
    if (result.startsWith("!")) throw new Error(result.slice(1));
    self.postMessage({result});
  } catch (e) {
    self.postMessage({error: e.message});
  }
};
