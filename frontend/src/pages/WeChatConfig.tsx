import { Button, Divider, Input, Space, Typography, message, Alert as AntAlert } from 'antd';
import { MessageSquare, Send } from 'lucide-react';
import { useState } from 'react';

import { SectionCard } from '../components/ui';
import { apiClient } from '../lib/api-client';

export default function WeChatConfig() {
  const [webhookUrl, setWebhookUrl] = useState('');
  const [testing, setTesting] = useState(false);
  const [sendingDaily, setSendingDaily] = useState(false);

  const handleTest = async () => {
    if (!webhookUrl) {
      message.warning('请输入 Webhook URL');
      return;
    }
    setTesting(true);
    try {
      const res = await apiClient.post<{ success: boolean; message: string }>(
        '/alerts/test-wechat',
        {
          webhook_url: webhookUrl,
        }
      );
      if (res.success) {
        message.success('测试消息发送成功');
      } else {
        message.error(res.message || '发送失败');
      }
    } catch {
      message.error('发送失败');
    } finally {
      setTesting(false);
    }
  };

  const handleDailyReport = async () => {
    setSendingDaily(true);
    try {
      const res = await apiClient.post<{ success: boolean; message: string }>(
        '/alerts/daily-report',
        {}
      );
      if (res.success) {
        message.success('日报已推送');
      } else {
        message.warning(res.message || '未配置 Webhook');
      }
    } catch {
      message.error('推送失败');
    } finally {
      setSendingDaily(false);
    }
  };

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <div>
        <Typography.Text type="secondary">运维</Typography.Text>
        <Typography.Title level={3} style={{ margin: 0 }}>
          <MessageSquare size={20} style={{ marginRight: 8, verticalAlign: 'middle' }} />
          企业微信配置
        </Typography.Title>
      </div>

      <SectionCard title="群机器人 Webhook 推送" sub="单向推送告警/恢复/日报消息">
        <Space orientation="vertical" style={{ width: '100%' }} size="middle">
          <div>
            <Typography.Text type="secondary">
              Webhook URL（从企业微信群机器人获取）
            </Typography.Text>
            <Input
              placeholder="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
              value={webhookUrl}
              onChange={(e) => setWebhookUrl(e.target.value)}
              style={{ marginTop: 4 }}
            />
            <Typography.Text
              type="secondary"
              style={{ fontSize: 12, display: 'block', marginTop: 4 }}
            >
              此 URL 仅用于前端测试发送。生产环境请在 .env 中设置 WECHAT_WEBHOOK_URL 环境变量。
            </Typography.Text>
          </div>

          <Space>
            <Button type="primary" icon={<Send size={16} />} onClick={handleTest} loading={testing}>
              测试发送
            </Button>
            <Button icon={<Send size={16} />} onClick={handleDailyReport} loading={sendingDaily}>
              推送日报
            </Button>
          </Space>
        </Space>
      </SectionCard>

      <Divider />

      <SectionCard title="内置 AI 机器人配置" sub="企业微信后台零代码配置">
        <AntAlert
          type="info"
          showIcon
          message="无需编写代码，在企业微信管理后台完成配置即可使用。"
          style={{ marginBottom: 16 }}
        />

        <Typography.Title level={5}>创建步骤</Typography.Title>
        <Typography.Paragraph>
          1. 登录{' '}
          <Typography.Link href="https://work.weixin.qq.com/wework_admin" target="_blank">
            企业微信管理后台
          </Typography.Link>
        </Typography.Paragraph>
        <Typography.Paragraph>
          2. 进入「应用管理」→「智能机器人」→「创建机器人」→ 选择「AI 智能机器人」
        </Typography.Paragraph>
        <Typography.Paragraph>3. 名称：三文鱼养殖助手</Typography.Paragraph>

        <Typography.Title level={5}>角色设定</Typography.Title>
        <Input.TextArea
          readOnly
          rows={6}
          value="你是三文鱼养殖智能投喂管理系统的 AI 助手，专门服务养殖场工作人员。

你的能力包括：
1. 回答三文鱼养殖知识问题（溶氧、水温、氨氮、投喂等）
2. 解释告警原因并给出处理建议
3. 提供日常养殖操作指导

回答风格要求：
- 简洁专业，优先给出可操作的结论
- 涉及告警时说明级别（P0/P1/P2）和处理建议
- 涉及水质参数时给出标准范围
- 遇到无法回答的问题，引导用户到 Web 管理后台查看"
          style={{ marginTop: 4 }}
        />

        <Typography.Title level={5} style={{ marginTop: 16 }}>
          欢迎语
        </Typography.Title>
        <Input.TextArea
          readOnly
          rows={4}
          value="你好，我是三文鱼养殖智能助手 🐟

我可以帮你：
• 养殖知识问答：直接描述你的问题
• 告警处理建议：告诉我告警类型和参数值
• 水质参数咨询：询问溶氧/水温/氨氮的安全范围

例如：「溶氧过低怎么办？」「三文鱼适宜水温是多少？」"
          style={{ marginTop: 4 }}
        />

        <Typography.Title level={5} style={{ marginTop: 16 }}>
          回复设置
        </Typography.Title>
        <Typography.Paragraph>
          • 联网搜索：<Typography.Text strong>关闭</Typography.Text>（养殖领域优先用知识集）
        </Typography.Paragraph>
        <Typography.Paragraph>
          • DeepSeek 快速回答：<Typography.Text strong>开启</Typography.Text>
        </Typography.Paragraph>
      </SectionCard>
    </Space>
  );
}
