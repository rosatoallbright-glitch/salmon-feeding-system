import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { App as AntApp, ConfigProvider } from 'antd';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import zhCN from 'antd/locale/zh_CN';

import App from './App';
import './index.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
});

/**
 * 主题：源力设计系统 (Yuanli Design System) token → antd ConfigProvider
 * 主色 #1664FF（源力蓝），4px 栅格，32px 操作高度，浅色侧边栏
 */
const theme = {
  token: {
    colorPrimary: '#1664ff',
    colorPrimaryHover: '#4585ff',
    colorPrimaryActive: '#0055ff',
    colorSuccess: '#2a814b',
    colorSuccessHover: '#309256',
    colorSuccessActive: '#237040',
    colorWarning: '#bd7e00',
    colorWarningHover: '#d08d06',
    colorWarningActive: '#996600',
    colorError: '#d7312a',
    colorErrorHover: '#ee3f38',
    colorErrorActive: '#bd2923',
    colorInfo: '#1664ff',
    colorTextBase: '#0c0d0e',
    colorBgBase: '#ffffff',
    borderRadius: 4,
    borderRadiusLG: 8,
    borderRadiusSM: 4,
    fontSize: 14,
    fontFamily:
      '"PingFang SC", "Microsoft YaHei", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
    controlHeight: 32,
    wireframe: false,
  },
  components: {
    Layout: {
      siderBg: '#fcfdfe',
      headerBg: '#ffffff',
      headerHeight: 56,
      bodyBg: '#f6f8fa',
      siderBorder: '1px solid #eaedf1',
    },
    Menu: {
      itemBg: 'transparent',
      itemColor: '#42464e',
      itemSelectedBg: '#f3f7ff',
      itemSelectedColor: '#1664ff',
      itemHoverBg: '#f6f8fa',
      itemHoverColor: '#1664ff',
      subMenuItemBg: 'transparent',
    },
    Card: {
      borderRadiusLG: 8,
      colorBorder: '#eaedf1',
      colorBgContainer: '#ffffff',
    },
    Table: {
      headerBg: '#f6f8fa',
      headerColor: '#42464e',
      rowHoverBg: '#f2f3f5',
      borderColor: '#eaedf1',
      cellPaddingBlock: 12,
    },
    Button: {
      borderRadius: 4,
      controlHeight: 32,
    },
    Input: {
      borderRadius: 4,
      controlHeight: 32,
      activeBorderColor: '#1664ff',
      hoverBorderColor: '#1664ff',
    },
    Select: {
      borderRadius: 4,
      controlHeight: 32,
    },
    Tag: {
      borderRadiusSM: 4,
    },
  },
};

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <ConfigProvider locale={zhCN} theme={theme}>
        <AntApp>
          <BrowserRouter>
            <App />
          </BrowserRouter>
        </AntApp>
      </ConfigProvider>
    </QueryClientProvider>
  </StrictMode>
);
