import React, { useRef, useState } from 'react';
import axios from 'axios';
import {
  Bot, FileText, UploadCloud, Send, Plus, Trash2, Sparkles,
  MessageSquare, LoaderCircle, Paperclip, ShieldCheck
} from 'lucide-react';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export default function App() {
  const [file, setFile] = useState(null);
  const [sessionId, setSessionId] = useState('');
  const [filename, setFilename] = useState('');
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState('');
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const fileInput = useRef(null);
  const bottomRef = useRef(null);

  const scrollDown = () => setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), 50);

  async function uploadDocument(selectedFile) {
    if (!selectedFile) return;
    const previousSessionId = sessionId;
    setError('');
    setUploading(true);
    setFile(selectedFile);
    setMessages([]);
    setSessionId('');
    setFilename('');
    const form = new FormData();
    form.append('file', selectedFile);
    try {
      const { data } = await axios.post(`${API}/upload`, form, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setSessionId(data.session_id);
      setFilename(data.filename);
      setMessages([{
        role: 'assistant',
        content: `Your document “${data.filename}” is ready. Ask me anything about its contents.`
      }]);
      if (previousSessionId) {
        try {
          await axios.delete(`${API}/session/${previousSessionId}`);
        } catch (e) {
          if (e.response?.status !== 404) {
            setError('The new document is ready, but the previous session could not be cleaned up.');
          }
        }
      }
    } catch (e) {
      setError(e.response?.data?.detail || 'Upload failed. Check that the backend is running.');
      setFile(null);
    } finally {
      setUploading(false);
    }
  }

  async function sendMessage(e) {
    e?.preventDefault();
    const text = question.trim();
    if (!text || !sessionId || busy) return;
    setMessages(prev => [...prev, { role: 'user', content: text }]);
    setQuestion('');
    setBusy(true);
    setError('');
    scrollDown();
    try {
      const { data } = await axios.post(`${API}/chat`, {
        session_id: sessionId,
        question: text
      });
      setMessages(prev => [...prev, { role: 'assistant', content: data.answer }]);
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not get an answer. Please try again.');
    } finally {
      setBusy(false);
      scrollDown();
    }
  }

  async function resetChat() {
    if (sessionId) {
      try { await axios.delete(`${API}/session/${sessionId}`); } catch { /* session may already be gone */ }
    }
    setFile(null);
    setSessionId('');
    setFilename('');
    setMessages([]);
    setQuestion('');
    setError('');
    if (fileInput.current) fileInput.current.value = '';
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Sparkles size={20} /></div>
          <div><strong>DocuMind</strong><span>AI DOCUMENT ASSISTANT</span></div>
        </div>
        <button className="new-chat" onClick={resetChat}><Plus size={17}/> New conversation</button>
        <div className="side-label">WORKSPACE</div>
        <div className={`doc-item ${filename ? 'active' : ''}`}>
          <FileText size={17}/>
          <span>{filename || 'No document uploaded'}</span>
        </div>
        <div className="sidebar-bottom">
          <div className="privacy"><ShieldCheck size={16}/><span>Documents processed by your backend</span></div>
          <div className="profile"><div className="avatar">AI</div><div><b>Document AI</b><small>Personal workspace</small></div></div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="mobile-brand"><Sparkles size={18}/> DocuMind</div>
          <div className="top-status"><span className="status-dot"/> AI assistant <span className="divider">/</span> Document Q&amp;A</div>
          <button className="icon-button" title="New conversation" onClick={resetChat}><Plus size={19}/></button>
        </header>

        <section className="content">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="hero-icon"><Bot size={30}/><span><Sparkles size={13}/></span></div>
              <div className="eyebrow">YOUR DOCUMENT, UNDERSTOOD</div>
              <h1>Chat with your<br/><em>documents.</em></h1>
              <p>Upload a document and ask questions. Get clear answers grounded in the content you provide.</p>
              <div className="upload-card">
                <input
                  ref={fileInput}
                  type="file"
                  accept=".pdf,.txt,.docx"
                  hidden
                  onChange={e => uploadDocument(e.target.files?.[0])}
                />
                <button className="drop-zone" onClick={() => fileInput.current?.click()} disabled={uploading}>
                  {uploading ? <LoaderCircle className="spin" size={25}/> : <UploadCloud size={27}/>}
                  <b>{uploading ? 'Processing document…' : 'Click to upload a document'}</b>
                  <span>PDF, DOCX or TXT · Maximum 15 MB</span>
                </button>
              </div>
              <div className="suggestions">
                <span><MessageSquare size={14}/> TRY ASKING</span>
                <div className="suggestion-pills">
                  {['Summarize this document', 'What are the key points?', 'Explain the main topic'].map(s =>
                    <button key={s} onClick={() => setQuestion(s)}>{s}</button>
                  )}
                </div>
              </div>
            </div>
          ) : (
            <div className="chat-area">
              <div className="chat-heading">
                <div><div className="eyebrow">ACTIVE DOCUMENT</div><h2>{filename}</h2></div>
                <span className="ready-pill"><span className="status-dot"/> Ready</span>
              </div>
              <div className="messages">
                {messages.map((m, i) => (
                  <div className={`message-row ${m.role}`} key={i}>
                    <div className="message-avatar">{m.role === 'assistant' ? <Bot size={17}/> : 'You'}</div>
                    <div className="message-body">
                      <b>{m.role === 'assistant' ? 'DocuMind' : 'You'}</b>
                      <p>{m.content}</p>
                    </div>
                  </div>
                ))}
                {busy && <div className="message-row assistant"><div className="message-avatar"><Bot size={17}/></div><div className="message-body"><b>DocuMind</b><p className="thinking"><LoaderCircle className="spin" size={15}/> Searching your document…</p></div></div>}
                <div ref={bottomRef}/>
              </div>
            </div>
          )}
          {error && <div className="error-banner">{error}</div>}
        </section>

        <footer className="composer-wrap">
          {!sessionId && messages.length === 0 && <div className="composer-hint">Upload a document to start a conversation</div>}
          <form className={`composer ${!sessionId ? 'disabled' : ''}`} onSubmit={sendMessage}>
            <button type="button" className="attach-button" title="Upload document" onClick={() => fileInput.current?.click()}><Paperclip size={19}/></button>
            <input
              value={question}
              onChange={e => setQuestion(e.target.value)}
              placeholder={sessionId ? 'Ask a question about your document…' : 'Upload a document to begin…'}
              disabled={!sessionId || busy}
            />
            <button className="send-button" type="submit" disabled={!sessionId || !question.trim() || busy}><Send size={17}/></button>
          </form>
          <div className="footer-note">AI can make mistakes. Verify important information against the original document.</div>
        </footer>
      </main>
    </div>
  );
}
