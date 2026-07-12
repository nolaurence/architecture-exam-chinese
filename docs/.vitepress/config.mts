import { defineConfig } from 'vitepress'

const chapters = [
  ['01', '计算机系统基础知识'],
  ['02', '嵌入式基础知识'],
  ['03', '计算机网络基础知识'],
  ['04', '信息系统基础知识'],
  ['05', '信息安全技术基础知识'],
  ['06', '系统工程基础知识'],
  ['07', '软件工程基础知识'],
  ['08', '数据库设计基础知识'],
  ['09', '系统架构设计基础知识'],
  ['10', '系统质量属性与架构评估'],
  ['11', '软件可靠性基础知识'],
  ['12', '软件架构的演化和维护'],
  ['13', '未来信息综合技术'],
  ['14', '系统规划'],
  ['15', '信息系统架构设计理论与实践'],
  ['16', '层次式架构设计理论与实践'],
  ['17', '云原生架构设计理论与实践'],
  ['18', '面向服务架构设计理论与实践'],
  ['19', '嵌入式系统架构设计理论与实践'],
  ['20', '通信系统架构设计理论与实践'],
  ['21', '安全架构设计理论与实践'],
  ['22', '大数据架构设计理论与实践'],
  ['23', '知识产权'],
  ['24', '应用数学'],
  ['25', '专业英语'],
  ['26', '论文写作'],
  ['27', '模拟试题 I（上午基础知识）'],
  ['28', '模拟试题 I（下午案例分析）'],
  ['29', '模拟试题 I（下午论文）'],
  ['30', '模拟试题 II（上午基础知识）'],
  ['31', '模拟试题 II（下午案例分析）'],
  ['32', '模拟试题 II（下午论文）']
]

const groups = [
  ['第一篇 架构设计基础', 0, 3],
  ['第二篇 架构设计专业知识', 3, 8],
  ['第三篇 架构设计高级知识', 8, 14],
  ['第四篇 架构设计实践知识', 14, 22],
  ['第五篇 架构设计补充知识', 22, 26],
  ['第六篇 架构设计模拟试题', 26, 32]
] as const

export default defineConfig({
  lang: 'zh-CN',
  title: '架构师 32 小时通关',
  description: '系统架构设计师考试 32 小时通关（第二版）在线阅读',
  cleanUrls: true,
  lastUpdated: false,
  head: [
    ['meta', { name: 'theme-color', content: '#b72f2a' }],
    ['meta', { name: 'robots', content: 'noindex, nofollow' }]
  ],
  themeConfig: {
    logo: '/book-mark.svg',
    siteTitle: '架构师 32 小时',
    nav: [
      { text: '开始阅读', link: '/chapters/01' },
      { text: '全部章节', link: '/contents' }
    ],
    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: '搜索', buttonAriaLabel: '搜索' },
          modal: {
            noResultsText: '没有找到相关内容',
            resetButtonTitle: '清除查询',
            footer: {
              selectText: '选择',
              navigateText: '切换',
              closeText: '关闭'
            }
          }
        }
      }
    },
    sidebar: groups.map(([text, start, end]) => ({
      text,
      collapsed: false,
      items: chapters.slice(start, end).map(([number, title]) => ({
        text: `${Number(number)}. ${title}`,
        link: `/chapters/${number}`
      }))
    })),
    outline: { level: [2, 3], label: '本章目录' },
    docFooter: { prev: '上一小时', next: '下一小时' },
    returnToTopLabel: '返回顶部',
    sidebarMenuLabel: '章节目录',
    darkModeSwitchLabel: '切换主题',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
    notFound: {
      title: '页面不存在',
      quote: '这一页没有出现在本书目录中。',
      linkLabel: '返回首页',
      linkText: '返回首页'
    }
  }
})
