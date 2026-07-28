import { Button, Flex, Typography, Input as AntInput, Tag } from 'antd';
import { Fish, Send, Sparkles, User } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { useState, useRef, useEffect } from 'react';

import { getAccessToken } from '../lib/api-client';

const PRESET_QUESTIONS = [
  '三文鱼适宜水温是多少？',
  'FCR 如何计算？',
  '溶氧过低怎么办？',
  '什么是 bFCR 和 eFCR？',
  '三文鱼日投饲率参考值',
];

interface Message {
  role: 'user' | 'ai';
  content: string;
}

export default function AiQa() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [currentAi, setCurrentAi] = useState('');
  const streamBuf = useRef('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [currentAi, messages.length]);

  const ask = async (question: string) => {
    if (!question.trim() || streaming) return;
    const q = question.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: q }]);
    setStreaming(true);
    setCurrentAi('');
    streamBuf.current = '';

    const token = getAccessToken();
    const resp = await fetch('/api/qa/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: JSON.stringify({ question: q }),
    });

    const reader = resp.body?.getReader();
    if (!reader) {
      setStreaming(false);
      return;
    }
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n\n');
      buffer = lines.pop() || '';
      for (const line of lines) {
        if (line.startsWith('data: ') && line !== 'data: [DONE]') {
          try {
            const d = JSON.parse(line.slice(6));
            streamBuf.current += d.content;
            setCurrentAi(streamBuf.current);
          } catch {
            /* skip malformed */
          }
        }
      }
    }

    setStreaming(false);
    setMessages((prev) => [...prev, { role: 'ai', content: streamBuf.current }]);
    setCurrentAi('');
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      ask(input);
    }
  };

  return (
    <div
      style={{ height: '100%', display: 'flex', flexDirection: 'column', boxSizing: 'border-box' }}
    >
      {/* ── 标题 ── */}
      <Flex align="center" gap={12} style={{ padding: '0 0 12px', flexShrink: 0 }}>
        <Flex
          align="center"
          justify="center"
          style={{
            width: 36,
            height: 36,
            borderRadius: 10,
            background: 'linear-gradient(135deg, #1664ff, #0ea5e9)',
          }}
        >
          <Fish size={20} color="#fff" strokeWidth={2} />
        </Flex>
        <div>
          <Typography.Title level={5} style={{ margin: 0 }}>
            AI 养殖助手
          </Typography.Title>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            <Sparkles size={11} style={{ marginRight: 3 }} />
            基于养殖知识库的智能问答
          </Typography.Text>
        </div>
      </Flex>

      {/* ── 消息区（唯一滚动区域） ── */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '16px 0',
          minHeight: 0,
        }}
      >
        {messages.length === 0 && (
          <Flex vertical gap={12} style={{ paddingTop: 20 }}>
            <Typography.Text type="secondary">试试这些问题：</Typography.Text>
            <Flex wrap="wrap" gap={8}>
              {PRESET_QUESTIONS.map((q) => (
                <Tag.CheckableTag
                  key={q}
                  checked={false}
                  style={{
                    padding: '6px 14px',
                    borderRadius: 20,
                    border: '1px solid #d9d9d9',
                    cursor: 'pointer',
                    fontSize: 13,
                  }}
                  onChange={() => ask(q)}
                >
                  {q}
                </Tag.CheckableTag>
              ))}
            </Flex>
          </Flex>
        )}

        {messages.map((msg, i) => {
          const isUser = msg.role === 'user';
          return (
            <Flex
              key={i}
              gap={12}
              style={{ marginBottom: 20, flexDirection: isUser ? 'row-reverse' : 'row' }}
            >
              <Flex
                align="center"
                justify="center"
                style={{
                  width: 34,
                  height: 34,
                  borderRadius: isUser ? '50%' : 10,
                  background: isUser ? '#f0f0f0' : 'linear-gradient(135deg, #1664ff, #0ea5e9)',
                  flexShrink: 0,
                  alignSelf: 'flex-start',
                  marginTop: 2,
                }}
              >
                {isUser ? (
                  <User size={17} color="#737a87" />
                ) : (
                  <Fish size={17} color="#fff" strokeWidth={2} />
                )}
              </Flex>
              <div
                style={{
                  maxWidth: '78%',
                  padding: '10px 14px',
                  borderRadius: 12,
                  lineHeight: 1.7,
                  fontSize: 13,
                  borderTopRightRadius: isUser ? 4 : 12,
                  borderTopLeftRadius: isUser ? 12 : 4,
                  background: isUser ? '#f6f8fa' : '#ffffff',
                  border: isUser ? '1px solid #eaedf1' : '1px solid #dbeafe',
                }}
              >
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              </div>
            </Flex>
          );
        })}

        {/* 流式输出中 */}
        {streaming && (
          <Flex gap={12} style={{ marginBottom: 20 }}>
            <Flex
              align="center"
              justify="center"
              style={{
                width: 34,
                height: 34,
                borderRadius: 10,
                background: 'linear-gradient(135deg, #1664ff, #0ea5e9)',
                flexShrink: 0,
                alignSelf: 'flex-start',
                marginTop: 2,
              }}
            >
              <Fish size={17} color="#fff" strokeWidth={2} />
            </Flex>
            <div
              style={{
                maxWidth: '78%',
                padding: '10px 14px',
                borderRadius: 12,
                lineHeight: 1.7,
                fontSize: 13,
                borderTopLeftRadius: 4,
                background: '#ffffff',
                border: '1px solid #dbeafe',
              }}
            >
              {currentAi ? (
                <ReactMarkdown>{currentAi}</ReactMarkdown>
              ) : (
                <Typography.Text type="secondary">
                  <Sparkles size={11} /> 正在检索知识库...
                </Typography.Text>
              )}
            </div>
          </Flex>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* ── 输入区 ── */}
      <Flex
        gap={10}
        style={{
          padding: '16px 0',
          borderTop: '1px solid #eaedf1',
          flexShrink: 0,
          background: '#f6f8fa',
        }}
      >
        <AntInput.TextArea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="输入养殖问题，Enter 发送，Shift+Enter 换行"
          autoSize={{ minRows: 1, maxRows: 4 }}
          disabled={streaming}
          variant="borderless"
          style={{
            flex: 1,
            background: '#fff',
            borderRadius: 10,
            border: '1px solid #d9d9d9',
            padding: '10px 14px',
            fontSize: 14,
            resize: 'none',
          }}
          styles={{ textarea: { padding: 0 } }}
        />
        <Button
          type="primary"
          icon={<Send size={15} />}
          onClick={() => ask(input)}
          disabled={streaming || !input.trim()}
          style={{ borderRadius: 10, height: 44, width: 44, flexShrink: 0 }}
        />
      </Flex>
    </div>
  );
}
