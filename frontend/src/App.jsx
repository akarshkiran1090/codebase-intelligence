import { useState } from "react";
import API from "./api";
import "./App.css";

function App() {
  const [file, setFile] = useState(null);

  const [analysis, setAnalysis] = useState(null);

  const [question, setQuestion] = useState("");

  const [output, setOutput] = useState("");

  const uploadRepo = async () => {
    const formData = new FormData();

    formData.append("file", file);

    const res = await API.post(
      "/upload",
      formData
    );

    setAnalysis(res.data);
  };

  const askAI = async () => {
    const res = await API.post(
      "/ask",
      {
        question
      }
    );

    setOutput(res.data.answer);
  };

  const reviewRepo = async () => {
    const res = await API.post(
      "/review"
    );

    setOutput(res.data.review);
  };

  const architectureRepo = async () => {
    const res = await API.post(
      "/architecture"
    );

    setOutput(res.data.architecture);
  };

  const readmeRepo = async () => {
    const res = await API.post(
      "/generate-readme"
    );

    setOutput(res.data.readme);
  };

  return (
    <div className="container">

      <h1>
        AI Repository Intelligence
      </h1>

      <div className="card">

        <input
          type="file"
          onChange={(e) =>
            setFile(
              e.target.files[0]
            )
          }
        />

        <button
          onClick={uploadRepo}
        >
          Upload Repository
        </button>

      </div>

      {analysis && (

        <div className="card">

          <h2>
            Repository Summary
          </h2>

          <p>
            Files:
            {analysis.files_found}
          </p>

          <p>
            Project Type:
            {analysis.project_types?.join(", ")}
          </p>

          <p>
            Entry Points:
            {analysis.entry_points?.join(", ")}
          </p>

          <p>
            Libraries:
            {analysis.external_libraries?.join(", ")}
          </p>

        </div>

      )}

      <div className="card">

        <h2>
          Ask AI
        </h2>

        <textarea
          value={question}
          onChange={(e) =>
            setQuestion(
              e.target.value
            )
          }
        />

        <button
          onClick={askAI}
        >
          Ask
        </button>

      </div>

      <div className="card">

        <button
          onClick={reviewRepo}
        >
          Review
        </button>

        <button
          onClick={architectureRepo}
        >
          Architecture
        </button>

        <button
          onClick={readmeRepo}
        >
          Generate README
        </button>

      </div>

      <div className="card">

        <h2>Output</h2>

        <div className="output-box">
          <pre>{output}</pre>
        </div>

      </div>

    </div>
  );
}

export default App;