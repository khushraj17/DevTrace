import { useState, useEffect, useRef } from "react";
import { useLocation } from "react-router-dom";
import { sendChatMessage } from "../services/api";

import {
  ArrowUp,
  Paperclip,
  Code2,
  GitBranch,
  Search,
  Sparkles,
} from "lucide-react";

import MarkdownMessage from
  "../components/chat/MarkdownMessage";

import "./Chat.css";
import "./input.css"

const suggestions = [
  {
    icon: Code2,
    title: "Explain this codebase",
    description: "Understand the project architecture",
    prompt: "Explain the overall architecture of this codebase.",
  },
  {
    icon: GitBranch,
    title: "Trace code flow",
    description: "Follow how different components interact",
    prompt: "Explain the main execution flow of this project.",
  },
  {
    icon: Search,
    title: "Find implementation",
    description: "Locate functions and implementations",
    prompt: "Where is the main implementation of this project?",
  },
];

function Chat() {
  const location = useLocation();

  const repositoryId = location.state?.repositoryId;
  const repositoryName = location.state?.name;
  const repositoryOwner = location.state?.owner;


  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const chatBodyRef = useRef(null);

useEffect(() => {
  const chatBody = chatBodyRef.current;

  if (chatBody) {
    chatBody.scrollTo({
      top: chatBody.scrollHeight,
      behavior: "smooth",
    });
  }
}, [messages]);


  const [loading, setLoading] = useState(false);
const [error, setError] = useState("");

const handleSend = async (event) => {
  event.preventDefault();

  const message = input.trim();

  if (!message || loading) return;

  if (!repositoryId) {
    setError("Repository information is missing. Please analyze a repository first.");
    return;
  }

  setError("");

  // Add user message
  setMessages((previous) => [
    ...previous,
    {
      id: crypto.randomUUID(),
      role: "user",
      content: message,
    },
  ]);

  setInput("");

  const textarea = document.querySelector(
    ".chat-input-box textarea"
  );

  if (textarea) {
    textarea.style.height = "24px";
  }

  setLoading(true);

  try {
    const result = await sendChatMessage(
      repositoryId,
      message
    );

    // Add actual RAG response
    setMessages((previous) => [
      ...previous,
      {
        id: crypto.randomUUID(),
        role: "assistant",
        content: result.answer,
        citations: result.citations || [],
        insufficientEvidence: result.insufficient_evidence,
      },
    ]);

  } catch (err) {
    setError(err.message || "Something went wrong.");
  } finally {
    setLoading(false);
  }
};

  const handleSuggestion = (prompt) => {
    setInput(prompt);
  };
  const handleInputChange = (event) => {
  setInput(event.target.value);

  event.target.style.height = "auto";
  event.target.style.height =
    `${Math.min(event.target.scrollHeight, 150)}px`;
};

    

  return (
    <div className="chat-page">
      {/* Header */}
      <header className="chat-header">
          <div className="chat-header-info">
            <h2>{repositoryName}</h2>

            {repositoryOwner && repositoryName && (
              <span className="chat-repository-path">
                {repositoryOwner}/{repositoryName}
              </span>
            )}
          </div>
        </header>

      {/* Chat body */}
      <section className="chat-body" ref={chatBodyRef}>
        {messages.length === 0 ? (
          <div className="chat-welcome">
            {/* <div className="chat-welcome-icon">
              <Sparkles size={25} />
            </div> */}

            <h2>Explore your codebase.</h2>

            <p>
              Ask questions, understand complex code,
              and discover how your repository works.
            </p>

            <div className="suggestion-grid">
              {suggestions.map((item) => {
                const Icon = item.icon;

                return (
                  <button
                    className="suggestion-card"
                    key={item.title}
                    onClick={() => handleSuggestion(item.prompt)}
                  >
                    <div className="suggestion-icon">
                      <Icon size={19} />
                    </div>

                    <div className="suggestion-content">
                      <h3>{item.title}</h3>
                      <p>{item.description}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="chat-messages">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`message-row ${message.role}`}
            >
              {message.role === "assistant" && (
                <div className="message-avatar">
                  <Code2 size={17} />
                </div>
              )}

              <div className="message-content">
                <div className="message-text">
                  <MarkdownMessage content={message.content} />
                </div>

                {message.citations?.length > 0 && (
                  <div className="message-citations">
                    <p>Sources</p>

                    {message.citations.map((citation) => (
                      <div
                        className="citation-item"
                        key={citation.source_id}
                      >
                        <span>{citation.source_id}</span>

                        <div>
                          <strong>{citation.qualified_name}</strong>
                          <small>
                            {citation.file_path} · Lines{" "}
                            {citation.start_line}–{citation.end_line}
                          </small>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && (
            <div className="message-row assistant">
              <div className="message-avatar">
                <Code2 size={17} />
              </div>

              <div className="message-content typing-indicator">
                DevTrace is thinking...
              </div>
            </div>
          )}
        </div>
        )}
      </section>

      {/* Chat input */}
      <div className="chat-input-section">
        <form className="chat-input-box" onSubmit={handleSend}>
          
          <div>
             <button
              type="button"
              className="input-tool-button"
              title="Attachments coming later"
              disabled
            >
              <Paperclip size={18} />
            </button>
          </div>
          <textarea
            value={input}
            onChange={handleInputChange}
            placeholder="Ask anything about your codebase..."
            rows={1}
            onKeyDown={(event) => {
              if (
                event.key === "Enter" &&
                !event.shiftKey &&
                !event.nativeEvent.isComposing
              ) {
                event.preventDefault();
                handleSend(event);
              }
            }}
          />

          <div className="chat-input-footer">
            {/* <button
              type="button"
              className="input-tool-button"
              title="Attachments coming later"
              disabled
            >
              <Paperclip size={18} />
            </button> */}

            <button
              type="submit"
              className="send-button"
              disabled={!input.trim() || loading}
              title="Send message"
            >
              <ArrowUp size={19} />
            </button>
          </div>
        </form>
        {error && (
          <p className="form-error">{error}</p>
        )}
        <p className="chat-disclaimer">
          DevTrace can make mistakes. Verify important code references.
        </p>
      </div>
    </div>
  );
}

export default Chat;
