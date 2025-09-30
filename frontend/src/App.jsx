import { useState, useRef, useEffect } from "react";
import { chat } from "./api";
import ReactMarkdown from "react-markdown";

export default function App() {
  const [msgs, setMsgs] = useState([{ role: "assistant", markdown: `# Welcome to PartSelect Chat Assistant! 👋

**PartSelect** is your trusted source for appliance parts and repair solutions. Visit our website at [https://www.partselect.com/](https://www.partselect.com/) to browse our extensive catalog of genuine OEM and aftermarket parts.

## How I can help you:

**🔧 Part Identification & Compatibility**
- Find the right parts for your specific appliance model
- Check compatibility before you purchase
- Get part numbers and specifications

**📋 Installation Guidance**
- Step-by-step installation instructions
- Required tools and safety precautions
- Tips for successful repairs

**🛠️ Troubleshooting Support**
- Diagnose common appliance problems
- Identify likely causes and solutions
- Determine if you need professional help

**💡 Expert Advice**
- Maintenance tips to extend appliance life
- When to repair vs. replace decisions
- Cost-effective repair solutions

I specialize in **refrigerators** and **dishwashers**, so feel free to ask about any issues, parts, or repairs for these appliances!

*What can I help you with today?*`, responseTime: null }]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const chatBodyRef = useRef(null);
  const abortControllerRef = useRef(null);

  // Auto-scroll to bottom when new messages are added
  useEffect(() => {
    if (chatBodyRef.current) {
      chatBodyRef.current.scrollTop = chatBodyRef.current.scrollHeight;
    }
  }, [msgs]);

  async function sendMessage(message) {
    if (!message?.trim() || busy) return;
    const startTime = Date.now();
    const user = { role: "user", markdown: message };
    setMsgs(m => [...m, user]);
    setBusy(true);

    // Create abort controller for this request
    abortControllerRef.current = new AbortController();

    try {
      const res = await chat(message, abortControllerRef.current.signal);
      const endTime = Date.now();
      const responseTime = endTime - startTime;
      const next = (res.messages ?? []).map(msg => ({
        ...msg,
        responseTime: msg.role === "assistant" ? responseTime : null
      }));
      setMsgs(m => [...m, ...next]);
    } catch (error) {
      if (error.name === 'AbortError') {
        // Request was cancelled
        setMsgs(m => [...m, { role: "assistant", markdown: "Hello! What can I help you with today?", responseTime: null }]);
      } else {
        const endTime = Date.now();
        const responseTime = endTime - startTime;
        setMsgs(m => [...m, { role: "assistant", markdown: "Sorry, I couldn't fetch that.", responseTime }]);
      }
    } finally {
      setBusy(false);
      abortControllerRef.current = null;
    }
  }

  async function send() {
    await sendMessage(text);
    setText("");
  }

  async function regenerate(msgIndex) {
    if (busy) return;

    // Find the user message that triggered this assistant response
    let userMsgIndex = msgIndex - 1;
    while (userMsgIndex >= 0 && msgs[userMsgIndex].role !== "user") {
      userMsgIndex--;
    }

    const userMsg = msgs[userMsgIndex];
    if (userMsg && userMsg.role === "user") {
      // Remove the assistant message and any subsequent messages
      setMsgs(m => m.slice(0, msgIndex));
      setBusy(true);

      // Create abort controller for this request
      abortControllerRef.current = new AbortController();

      const startTime = Date.now();
      try {
        const res = await chat(userMsg.markdown, abortControllerRef.current.signal);
        const endTime = Date.now();
        const responseTime = endTime - startTime;
        const next = (res.messages ?? []).map(msg => ({
          ...msg,
          responseTime: msg.role === "assistant" ? responseTime : null
        }));
        setMsgs(m => [...m, ...next]);
      } catch (error) {
        if (error.name === 'AbortError') {
          // Request was cancelled
          setMsgs(m => [...m, { role: "assistant", markdown: "Hello! What can I help you with today?", responseTime: null }]);
        } else {
          const endTime = Date.now();
          const responseTime = endTime - startTime;
          setMsgs(m => [...m, { role: "assistant", markdown: "Sorry, I couldn't fetch that.", responseTime }]);
        }
      } finally {
        setBusy(false);
        abortControllerRef.current = null;
      }
    }
  }

  function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
      // Could add a toast notification here
    });
  }

  function cancelRequest() {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
  }

  return (
    <div style={styles.wrap}>
      <style>
        {`
          @keyframes pulse {
            0%, 80%, 100% { opacity: 0.3; }
            40% { opacity: 1; }
          }
          .loading-dot:nth-child(1) { animation-delay: 0s; }
          .loading-dot:nth-child(2) { animation-delay: 0.3s; }
          .loading-dot:nth-child(3) { animation-delay: 0.6s; }
        `}
      </style>
      <header style={styles.header}>
        <div style={{display:"flex",alignItems:"center",gap:12}}>
          <img src="/partselect.png" alt="PartSelect" style={{height:"40px", width:"40px", borderRadius:"4px"}} />
          <div style={{display:"flex",flexDirection:"column",gap:2}}>
            <strong style={{color:"white",fontSize:"18px",lineHeight:"1"}}>PartSelect</strong>
            <span style={{color:"rgba(255,255,255,0.8)",fontSize:"12px",lineHeight:"1"}}>Chat Assistant</span>
          </div>
        </div>
        <div style={{display:"flex",flexDirection:"column",alignItems:"flex-end",gap:2}}>
          <div style={{color:"white",fontSize:"12px",fontWeight:"500"}}>📞 1-800-PARTS-01</div>
          <a
            href="https://www.partselect.com/"
            target="_blank"
            rel="noopener noreferrer"
            style={{color:"rgba(255,255,255,0.8)",fontSize:"11px",textDecoration:"none",cursor:"pointer"}}
            onMouseEnter={(e) => e.target.style.textDecoration = "underline"}
            onMouseLeave={(e) => e.target.style.textDecoration = "none"}
          >
            www.partselect.com
          </a>
        </div>
      </header>

      <div ref={chatBodyRef} style={styles.body}>
        {msgs.map((m,i) => (
          <div key={i} style={styles.messageContainer}>
            <div style={{
              ...styles.bubble,
              background: m.role==="user" ? "#e3f2fd" : "#f9f9f9",
              borderColor: m.role==="user" ? "#90caf9" : "#ddd",
              alignSelf: m.role==="user" ? "flex-end" : "flex-start",
              maxWidth: "calc(100% - 48px)"
            }}>
              <ReactMarkdown
                components={{
                  p: ({children}) => <p style={{margin: "0 0 8px 0", lineHeight: "1.6", fontSize: "14px"}}>{children}</p>,
                  strong: ({children}) => <strong style={{fontWeight: "600", color: "#222", fontSize: "14px"}}>{children}</strong>,
                  em: ({children}) => <em style={{fontStyle: "italic", fontSize: "14px"}}>{children}</em>,
                  ul: ({children}) => <ul style={{margin: "8px 0 16px 0", paddingLeft: "20px", listStyleType: "disc", fontSize: "14px"}}>{children}</ul>,
                  ol: ({children}) => <ol style={{margin: "8px 0 16px 0", paddingLeft: "20px", fontSize: "14px"}}>{children}</ol>,
                  li: ({children}) => <li style={{margin: "2px 0", lineHeight: "1.5", fontSize: "14px"}}>{children}</li>,
                  h1: ({children}) => <h1 style={{margin: "20px 0 12px 0", fontSize: "18px", fontWeight: "bold", color: "#222"}}>{children}</h1>,
                  h2: ({children}) => <h2 style={{margin: "18px 0 10px 0", fontSize: "14px", fontWeight: "bold", color: "#222"}}>{children}</h2>,
                  h3: ({children}) => <h3 style={{margin: "16px 0 8px 0", fontSize: "14px", fontWeight: "bold", color: "#222"}}>{children}</h3>,
                  h4: ({children}) => <h4 style={{margin: "14px 0 6px 0", fontSize: "14px", fontWeight: "bold", color: "#222"}}>{children}</h4>,
                  blockquote: ({children}) => <blockquote style={{margin: "12px 0", paddingLeft: "16px", borderLeft: "3px solid #ddd", fontStyle: "italic", color: "#666", fontSize: "14px"}}>{children}</blockquote>,
                  code: ({children}) => <code style={{backgroundColor: "#f5f5f5", padding: "2px 4px", borderRadius: "3px", fontSize: "14px", fontFamily: "monospace"}}>{children}</code>,
                  pre: ({children}) => <pre style={{backgroundColor: "#f5f5f5", padding: "12px", borderRadius: "6px", overflow: "auto", fontSize: "14px", fontFamily: "monospace", margin: "12px 0"}}>{children}</pre>,
                  a: ({children, href}) => <a href={href} target="_blank" rel="noopener noreferrer" style={{color: "#4a7c7e", textDecoration: "underline", fontSize: "14px"}}>{children}</a>
                }}
              >
                {m.markdown}
              </ReactMarkdown>
            </div>
            {m.role === "assistant" && (
              <div style={{...styles.actionButtons, alignSelf: "flex-start"}}>
                <button
                  onClick={() => copyToClipboard(m.markdown)}
                  style={styles.actionBtn}
                  title="Copy to clipboard"
                >
                  📋
                </button>
                <button
                  onClick={() => regenerate(i)}
                  style={styles.actionBtn}
                  title="Regenerate response"
                >
                  🔄
                </button>
                {m.responseTime && (
                  <span style={styles.responseTime}>
                    ⏱️ {(m.responseTime / 1000).toFixed(1)}s
                  </span>
                )}
              </div>
            )}
          </div>
        ))}
      </div>

      <div style={styles.inputRow}>
        <div style={styles.inputContainer}>
          {busy && (
            <div style={styles.loadingIndicator}>
              <div style={styles.loadingDots}>
                <span className="loading-dot" style={styles.dot}>●</span>
                <span className="loading-dot" style={styles.dot}>●</span>
                <span className="loading-dot" style={styles.dot}>●</span>
              </div>
              <span style={styles.loadingText}>Processing your request...</span>
            </div>
          )}
          <div style={styles.inputWrapper}>
            <input
              value={text}
              onChange={e=>setText(e.target.value)}
              onKeyDown={e=>e.key==="Enter" && send()}
              placeholder="Ask about refrigerator or dishwasher parts…"
              style={styles.input}
              disabled={busy}
            />
            <button
              disabled={false}
              onClick={busy ? cancelRequest : send}
              style={{
                ...styles.btn,
                background: busy ? "#ff4444" : "#f4b942",
                color: busy ? "white" : "#333"
              }}
            >
              {busy ? "🗑️ Cancel" : "Send"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

const styles = {
  wrap:{height:"100vh",minHeight:"100vh",width:"100vw",display:"flex",flexDirection:"column",background:"#fff",color:"#333",fontFamily:"Arial,Helvetica,sans-serif",margin:0,padding:0,overflow:"hidden"},
  header:{display:"flex",justifyContent:"space-between",alignItems:"center",padding:"12px 16px",background:"#4a7c7e",borderBottom:"1px solid #3a6c6e"},
  body:{flex:1,overflow:"auto",display:"flex",flexDirection:"column",gap:12,padding:"16px",paddingBottom:"80px",alignItems:"center"},
  messageContainer:{display:"flex",flexDirection:"column",gap:4,width:"100%",maxWidth:"800px"},
  bubble:{padding:"12px 16px",borderRadius:8,boxShadow:"0 2px 4px rgba(0,0,0,.1)",border:"1px solid #ddd",wordWrap:"break-word",background:"#f9f9f9"},
  actionButtons:{display:"flex",gap:4,marginTop:4,alignItems:"center"},
  actionBtn:{background:"#f0f0f0",border:"1px solid #ddd",borderRadius:4,padding:"4px 8px",cursor:"pointer",fontSize:"12px",color:"#666",transition:"background 0.2s"},
  responseTime:{fontSize:"11px",color:"#888",marginLeft:4,display:"flex",alignItems:"center",gap:2},
  inputRow:{position:"fixed",bottom:0,left:0,right:0,display:"flex",gap:8,padding:"12px 16px",background:"#4a7c7e",borderTop:"1px solid #3a6c6e",justifyContent:"center"},
  inputContainer:{position:"relative",display:"flex",flexDirection:"column",gap:8,width:"100%",maxWidth:"800px"},
  loadingIndicator:{position:"absolute",bottom:"100%",left:0,right:0,display:"flex",alignItems:"center",gap:8,padding:"8px 12px",backgroundColor:"rgba(255,255,255,0.1)",borderRadius:6,marginBottom:8},
  // loadingIndicator:{display:"flex",alignItems:"center",gap:8,padding:"8px 12px",backgroundColor:"rgba(255,255,255,0.1)",borderRadius:6,marginBottom:8},
  loadingDots:{display:"flex",gap:4},
  dot:{color:"#333",fontSize:"12px",animation:"pulse 1.5s ease-in-out infinite"},
  loadingText:{color:"#333",fontSize:"12px",fontWeight:"500"},
  inputWrapper:{display:"flex",gap:8,width:"100%"},
  input:{flex:1,padding:"12px 16px",border:"1px solid #ccc",borderRadius:6,fontSize:"14px"},
  btn:{background:"#f4b942",color:"#333",border:"none",padding:"12px 20px",borderRadius:6,cursor:"pointer",fontWeight:"bold",fontSize:"14px"},
  btnHover:{background:"#e6a632"}
};
