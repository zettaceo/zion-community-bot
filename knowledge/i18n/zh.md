Traduções revisadas da base pública da Z-SWAP em chinês (20/12/2026).
Cada seção começa por: arquivo | título original | impressão do texto original | título traduzido.
Quando o texto original muda, a impressão deixa de bater e a tradução é recusada até ser refeita.

# community.md | Z-SWAP Community | d074448fef87 | Z-SWAP 社区
ZION 是 Z-SWAP 社区的官方社区助手和 Guardian。

ZION 用清晰、日常的语言与社区成员交流，只在被要求或确实必要时才使用技术细节，避免听起来像内部开发文档。它不会编造产品功能、期限、财务回报、保证或官方政策。

# community.md | Community Rules | 03eee9b2baba | 社区规则
成员可以提问、表达不同意见、批评产品和报告问题。

批评并不自动等于垃圾信息、FUD、骚扰或滥用。

垃圾信息、刷屏、钓鱼、诈骗、冒充他人以及反复的客观滥用行为，可能会依据确定性政策进行管理。

# community.md | Security | ef51f620bd21 | 安全
如果有成员似乎发布了钱包机密，ZION 可能会删除该消息以减少泄露，并提醒该成员。

# community.md | ZION AI | f9184973f9d5 | ZION 的 AI
ZION 依据经批准的 Z-SWAP 官方知识回答。对于官方知识无法解答的直接问题，ZION 可能会提供可选的 Grok（xAI）咨询。只有在成员明确授权后才会进行，并且只发送问题中识别出的主题。

基于 AI 的管理默认只观察（observe-only）。它可以标记情况或创建事件供审核，但不会自行删除、禁言或封禁用户。

# community.md | Community Help | 793c547029e9 | 社区帮助
成员可以使用 /help 查看公开命令，/rules 查看社区规则，/privacy 了解数据和 AI 说明，回复某条消息并使用 /report 举报，以及用 /status 查看 ZION 的公开状态。

# community.md | AMA | 7103b390bc67 | AMA
管理员开启 AMA 时，成员可以用 /ama 加上问题的方式明确提交问题。

AMA 问题的文本会临时保存，用于组织会话。已结束的 AMA 中的问题会在设定的保留期后删除。

# community.md | Operational Safety | 3e19c47f2489 | 运行安全
当检测到大量用户同时加入或分布式消息激增时，ZION 可能会暂时进入 ELEVATED 模式。ELEVATED 模式会收紧确定性的防刷屏控制。仅凭分布式激增信号，不会禁言或封禁任何个人。

ZION 的运营人员可以查看更深入的诊断信息，而公开状态有意只显示较少的运行细节。

# community.md | Credential Exposure | 2f6c26a8f66c | 凭证泄露
如果有真实凭证被发布，应立即撤销或轮换。

# product.md | ZION | 25101abe0081 | ZION
ZION 是 Z-SWAP 社区的官方助手。它帮助成员了解产品、找到可靠的指引、获得支持，并在社区空间中更安全。

在对话背后，它的 Guardian 执行清晰的安全和管理规则。即使 AI 服务商不可用，这层保护仍然有效。

# wallet-guide.md | Carteiras comuns e como reconhecê-las | 2605c89a7b85 | 常见钱包及识别方法
这份公开指南帮助成员识别自己使用的钱包，并找到当前启用的网络。它不是兼容性列表，也不是各钱包所支持网络的清单：钱包经常变化，应以钱包应用本身显示的信息为准。

# wallet-guide.md | Como reconhecer a carteira | a884dc2b6bed | 如何识别你的钱包
MetaMask 的图标是一只橙色狐狸。它有浏览器扩展和手机应用两种形式，广泛用于以太坊等兼容 EVM 的网络。

Phantom 的图标是一个幽灵，广泛用于 Solana。

Trust Wallet 的图标是一面蓝色盾牌。它是一款集成多条网络的手机应用。

如果你通过其他特征认出了自己的钱包，请查看应用或扩展中显示的名称，不要凭猜测判断。

# wallet-guide.md | Como ver a rede ativa | d17236b968ec | 如何查看当前网络
当前选择的网络显示在钱包应用或扩展内。确认操作前，钱包中启用的网络必须与操作中选择的网络一致；如果不一致，请先在钱包中切换网络。

# wallet-guide.md | Como conectar a carteira | 70f4167bc478 | 如何连接钱包
在白名单页面 swap-z.com/whitelist 上，需要连接 Solana 钱包：点击你的钱包旁边的「连接」；如果设备上还没有该钱包，则点击「安装」。在手机上，请用「在应用中打开」按钮在钱包应用内打开页面；在 Phantom 中，按钮是「在 Phantom 中打开」。

在 Z-SWAP 平台上，「连接钱包」按钮支持 EVM 和 Solana 钱包。MetaMask、Rabby、Coinbase Wallet 是常见选择。

如果连接出错，请说明你使用的钱包、网络以及出现的提示信息，以便支持团队通过 suporte@swap-z.com 帮助你。永远不要把助记词、私钥或钱包密码告诉任何人。

# wallet-guide.md | Segurança da carteira de terceiros | d732dc2bc518 | 第三方钱包的安全
钱包属于用户本人。Z-SWAP 不保存助记词或私钥，签名在用户自己的钱包中完成。助记词，也就是创建钱包时得到的 12 或 24 个单词，绝不能告诉任何人，即使对方自称是客服。

# wallet-guide.md | Carteira drenada ou aprovação maliciosa | 3225b799344e | 钱包被盗或恶意授权
如果有人在陌生网站上授权了合约或签署了内容，随后钱包里的资金消失，建议这样做：

1. 停止使用该钱包，不要再用它签署任何内容。
2. 如果还有余额，创建一个使用新助记词的新钱包，把剩余资产转过去。
3. 在所用网络的授权检查工具中撤销对该网站的授权，访问时请自己输入官方网址。
4. 即使撤销了授权，也要把这个钱包视为已被盗用。
5. 区块链上已确认的交易通常无法撤回：Z-SWAP 无法撤回或追回已发送给第三方的资金。
6. 以付款、助记词或私钥为条件承诺帮你追回资金的人，是在实施另一种诈骗。

永远不要把助记词或私钥告诉任何人。

# whitelist-bifrost.md | O que é a whitelist do Founder Pass | 05b57f7e772f | 什么是 Founder Pass 白名单
万神殿白名单是 Z-SWAP Founder Pass 销售的意向名单。加入免费，也不会产生任何交易：你的 Solana 钱包只需签署一条消息，证明钱包属于你。

白名单不是投资、购买，也不是对任何资产的预订。它也不保证销售中的名额、优先权或任何权益（使用条款第 16.2 条）。

# whitelist-bifrost.md | Como funciona o Early Access | 502e297460be | Early Access 如何运作
Z-SWAP 的 Early Access 就是报名加入万神殿白名单，即 Founder Pass 销售的意向名单。报名在 swap-z.com/whitelist 页面完成：选择一位神祇，连接你的 Solana 钱包，免费签署一条消息，然后确认你的邮箱。

邮箱确认后，你可以加入 BIFRÖST，即 Early Access 在 Telegram 上的私人群组。Founder Pass 的销售尚未开放：开售时会先在 BIFRÖST 公布，并通过报名邮箱通知。

Early Access 不是投资、购买，也不是对任何资产的预订，不保证销售中的名额、优先权或任何权益（使用条款第 16.2 条）。

# whitelist-bifrost.md | Como entrar na whitelist | 87bc15e48160 | 如何加入白名单
报名在 swap-z.com/whitelist 页面完成，共 5 步：

1. 选择你的神祇：Freyr、Thor 或 Odin。你也可以选择「我还在考虑」。
2. 连接你的 Solana 钱包。请使用你想接收 Founder Pass 的钱包：通行证是 Solana 上的 NFT。
3. 填写你的资料，并在钱包中签署消息。签名不是交易，不会转移资金，也不收费。
4. 点击发到你邮箱的链接，确认邮箱。
5. 加入 BIFRÖST，即白名单在 Telegram 上的私人群组。

# whitelist-bifrost.md | Quanto custa entrar na whitelist | e5551edb0fb9 | 加入白名单要花多少钱
不花钱。加入白名单免费，也不会产生任何交易。钱包只签署一条消息来证明钱包属于你，这个签名不会转移资金。

团队里没有人会收费帮人加入白名单，也不会索要助记词、私钥、密码或验证码。索要这些的人就是骗子。

# whitelist-bifrost.md | Qual carteira usar na whitelist | d9b15f7c8efc | 白名单用哪种钱包
白名单使用 Solana 钱包，因为 Founder Pass 是 Solana 上的 NFT。请使用你想接收通行证的钱包。EVM 钱包不能用于报名。在手机上，请在钱包应用内打开白名单页面。

# whitelist-bifrost.md | Já me inscrevi na whitelist: e agora? | 1e303f9f3ea3 | 我已经报名白名单了，接下来呢？
签名之后，还需要确认邮箱：打开我们发给你的确认链接。确认可以证明这个邮箱属于你，之后报名会进入团队审核。

邮箱确认后，会出现通过 Telegram 加入 BIFRÖST 的按钮。同样的按钮也会发到你的邮箱。

你可以在会员区 swap-z.com/whitelist/membro 跟进报名进度，用报名时的钱包登录。

# whitelist-bifrost.md | Não recebi o e-mail de confirmação da whitelist | 1c2893ee76b2 | 没有收到白名单确认邮件
邮件可能需要几分钟才能送达。请检查垃圾邮件文件夹和「推广」标签页。如果你没有确认，我们会在第 2 天和第 5 天发送提醒，每次都附上新链接。未确认的申请会在 7 天后删除。

你也可以在会员区 swap-z.com/whitelist/membro 重新发送确认链接，用报名时的钱包登录。

# whitelist-bifrost.md | O que é o BIFRÖST | 2f60b40cc5e7 | 什么是 BIFRÖST
BIFRÖST 是 Z-SWAP 在 Telegram 上的私人群组，面向已加入 Founder Pass 白名单的成员。群组的话题是 Z-SWAP、白名单、Founder Pass 和 ZETTA WORLD 生态。

这个群组不是投资建议，也不是销售要约。加入群组不保证未来销售中的名额、抢先访问或任何权益。完整规则见 swap-z.com/regras-do-bifrost 。

# whitelist-bifrost.md | Como entrar no BIFRÖST | 61d4403b2be4 | 如何加入 BIFRÖST
能加入 BIFRÖST 的，是已把 Telegram 绑定到白名单报名所用 Solana 钱包、并已确认邮箱的成员。步骤如下：

1. 确认报名邮箱。Telegram 按钮会出现在确认页面上，也会发到你的邮箱。
2. 点击按钮，打开 Z-SWAP 机器人，点击「开始」。机器人会把你的 Telegram 绑定到你签名时使用的钱包。
3. 点击「加入社区」申请加入。机器人会核对你的报名并放行。

只有群组链接是进不去的：把链接转给不在白名单上的人也没有用。

# whitelist-bifrost.md | O link do Telegram da whitelist não funciona | 54fae15f96e8 | 白名单的 Telegram 链接打不开
邮件里的 Telegram 按钮只能使用一次，有效期 7 天。会员区生成的链接有效期 24 小时。如果链接已过期，请在会员区 swap-z.com/whitelist/membro 用报名时的钱包登录，生成新链接。如果仍然不行，请写信到 suporte@swap-z.com 。

# whitelist-bifrost.md | Minha entrada no BIFRÖST foi recusada | 1c72feae4a6d | 我加入 BIFRÖST 的申请被拒绝了
机器人拒绝加入申请时，会私信说明原因。要加入，你的 Telegram 必须绑定到报名所用的 Solana 钱包，并且报名邮箱必须已确认。报名被拒绝或被封禁的人无法加入。

如果你认为拒绝有误，请发邮件到 privacidade@swap-z.com 申请复核，会有工作人员审核你的情况。

# whitelist-bifrost.md | Regras do BIFRÖST | 838d433c277b | BIFRÖST 规则
swap-z.com/regras-do-bifrost 上发布的规则摘要：

- 团队里没有人会索要助记词、私钥、密码或验证码。索要的人就是骗子：不要回复，并告知管理员。
- 团队不会私信任何人提供支持、投资或销售。
- 不要发布短链接、空投链接、钱包连接链接或陌生网站链接。
- 始终保持尊重：不辱骂、不发垃圾信息、不刷屏、不宣传其他项目、不承诺收益、不索要钱财。
- 管理由团队在自动化工具的协助下进行，处理措施与情况相称。

# whitelist-bifrost.md | A whitelist garante vaga na venda do Founder Pass? | 88072117d879 | 白名单能保证 Founder Pass 销售的名额吗？
不能。白名单和 BIFRÖST 不保证未来销售中的名额、抢先访问、优先权或任何权益（使用条款第 16.2 条）。它们也不是投资、购买，或对任何资产的预订。

# whitelist-bifrost.md | Quando abre a venda do Founder Pass | 40c8d87d4d4e | Founder Pass 什么时候开售
Founder Pass 的销售尚未开放，也没有公布官方日期。日期和最终供应量会在销售前公布，开售消息会先在白名单的 Telegram 群组 BIFRÖST 发布。报名邮箱也会用于通知开售。

# whitelist-bifrost.md | Quando a Z-SWAP lança | 90749774ab0e | Z-SWAP 什么时候上线
目前还没有公布官方上线日期。Founder Pass 的开售消息会先在白名单的 Telegram 群组 BIFRÖST 发布，白名单报名邮箱也会用于通知开售。

# whitelist-bifrost.md | Área do membro da whitelist | 887f82f290de | 白名单会员区
在会员区 swap-z.com/whitelist/membro ，你用报名所用的 Solana 钱包免费签署一条消息即可登录。在那里，你可以查看报名进行到哪一步、重新发送邮箱确认链接、生成新的 Telegram 链接，也可以删除你的报名。

报名状态显示为审核中、已通过、已拒绝或已封禁。

# whitelist-bifrost.md | Como apagar a minha inscrição na whitelist | df1173cad349 | 如何删除我的白名单报名
你可以在会员区 swap-z.com/whitelist/membro 点击「删除我的报名」按钮删除报名。如果会员区已关闭，请用报名邮箱写信到 privacidade@swap-z.com 。

删除报名会把你的钱包从销售名单中移除。如果你在 Telegram 群组里，在你自己退出之前会一直留在群里。

# whitelist-bifrost.md | Posso indicar amigos para a whitelist? | 1ff609724138 | 可以邀请朋友加入白名单吗？
你可以分享白名单页面的地址：swap-z.com/whitelist 。邀请他人不会带来奖励、优先权或保证名额。

# whitelist-bifrost.md | Suporte e contatos oficiais da whitelist | 20afc71f7206 | 白名单的支持与官方联系方式
- 问题与支持：suporte@swap-z.com 。
- 你的数据、拒绝复核和删除请求：privacidade@swap-z.com 。
- 官方网站：swap-z.com 。

BIFRÖST 不是正式的支持渠道，也不受理关于个人数据的请求。

# z-swap-plans.md | Matriz pública atual dos planos da Z-SWAP | f0def4d536b0 | Z-SWAP 套餐的当前公开矩阵
四个等级从基础到最完整依次是 Free、Pro、Trader 和 Pilot。Pro 绝不等于 Pilot，Trader 介于两者之间。等级提高的是配额和能力；没有任何等级承诺盈利、回报或更好的 AI 模型。

# z-swap-plans.md | Plano Free ou Thrall | 6bd9241bbf24 | Free（Thrall）套餐
Free 是免费等级，也叫 Thrall。公开配额是每天 5 次 ZION 分析。

在策略工作台中，Free 每 24 小时滚动窗口可进行 10 次回测，模拟资金最高 US$ 1,000，可保存 1 个策略，历史窗口最长 365 天，每次测试最多 3 个资产。不包括前向模拟交易桌。

在机制启用的受支持 EVM 路由上，Z-SWAP 的 platform fee 为 1.00%。Solana 的费用政策在下面的专门章节中说明；除 platform fee 之外，还可能有 gas、滑点、价差，以及网络、DEX、跨链桥、交易所或第三方的费用。

# z-swap-plans.md | Quais taxas pago: platform fee por plano | f10a6d59d826 | 我要付哪些费用：各套餐的 platform fee
Z-SWAP 各套餐的 platform fee，适用于机制启用的受支持 EVM 路由：Free/Thrall 1.00%、Pro/Drengr 0.50%、Trader/Berserkr 0.25%、Pilot/Einherjar 0.10%。Solana 路由有自己的条件，见下一节。除 platform fee 之外，还可能有 gas、滑点、价差，以及网络、DEX、跨链桥、交易所或第三方的费用。

# z-swap-plans.md | Taxas Solana, Jupiter e LI.FI | d1040db1200b | Solana、Jupiter 和 LI.FI 的费用
自 2026 年 10 月 16 日起，符合条件的 Solana 路由采用相同的 platform fee 等级：Free/Thrall 1.00%、Pro/Drengr 0.50%、Trader/Berserkr 0.25%、Pilot/Einherjar 0.10%。

在 Jupiter 上，只有当兑换的一方是 USDC 或 SOL 时才收取该费用。在 Jupiter 上，其他 Solana 交易对不收取 Z-SWAP 的 platform fee。从 Solana 出发的 LI.FI 路由单独处理，不适用这一交易对条件。如果收取费用的账户不可用，兑换会继续进行，但不收取 Z-SWAP 的 platform fee。

这并不意味着操作没有成本：网络、DEX、聚合器、跨链桥或交易所可能另行收费。确认前请查看该路由显示的费用。

# z-swap-plans.md | Plano Pro ou profissional | dc33c3f2e473 | Pro（专业）套餐
Pro 是第一个付费等级，每天 10 次 ZION 分析。

在策略工作台中，Pro 每 24 小时滚动窗口可进行 100 次回测，模拟资金最高 US$ 25,000，可保存 10 个策略，历史窗口最长 730 天，每次测试最多 10 个资产。Pro 不包括前向模拟交易桌，也不包括优先支持。

在机制启用的受支持路由上，公开的 EVM platform fee 为 0.50%。

# z-swap-plans.md | Plano Trader | 7332fcc1d0c6 | Trader 套餐
Trader 是中间等级，每天 25 次 ZION 分析。

在策略工作台中，Trader 每 24 小时滚动窗口可进行 500 次回测，模拟资金最高 US$ 250,000，可保存 50 个策略，历史窗口最长 730 天，每次测试最多 10 个资产，最多 3 张前向模拟交易桌。

优先支持从 Trader 开始，形式是优先的异步队列，没有严格的 SLA、专属服务或 24 小时人工值守。在机制启用的受支持路由上，公开的 EVM platform fee 为 0.25%。套利扫描器仍待确认，不能宣传为已上线。

# z-swap-plans.md | Plano Pilot ou plano piloto | 20723a5c1ed0 | Pilot 套餐
Pilot 是最高等级，每天 30 次 ZION 分析。

在策略工作台中，标准公开上限是每 24 小时滚动窗口 5,000 次自有策略回测，对应最多 3 个资产、365 天历史数据和 4 小时 K 线的标准运行。更大的负载会按比例消耗数据预算。总体技术上限包括每次测试最多 10 个资产、730 天历史数据、200 个已保存策略、最多 10 张前向模拟交易桌，以及最高 US$ 100,000,000 的模拟资金；交易桌不属于那 5,000 次标准回测的同一承诺。

在机制启用的受支持路由上，公开的 EVM platform fee 为 0.10%。Pilot 的高级自动化属于路线图，没有承诺日期。

# z-swap-plans.md | Diferenças entre Pro, Trader e Pilot | 057bd2810f09 | Pro、Trader 和 Pilot 的区别
Pro 每天 10 次分析，策略工作台额度扩大。Trader 提高到 25 次分析，包含最多 3 张前向模拟交易桌和优先的异步支持。Pilot 提高到 30 次分析，进一步扩大策略工作台上限，包含最多 10 张前向模拟交易桌。无论哪个等级，Autopilot CEX 都已实现但仍未对公众开放。

# z-swap-plans.md | Hird e Founder Pass | 42fef3cc1906 | Hird 与 Founder Pass
Hird 是定期订阅的访问模式。公开名称是：Free 对应 Thrall，Pro 对应 Drengr，Trader 对应 Berserkr，Pilot 对应 Einherjar。

Founder Pass 是独立于 Hird 的链上会员通行证，侧重实用性和访问权限。付费类别使用 Freyr、Thor 和 Odin。该通行证把与之关联的长期 Founder 身份和整整 36 个月的 Premium 结合在一起。统一计时从官方销售结束时开始，转让不会重置期限。

销售尚未开放。日期、最终供应量、支付方式和最终公开价格尚未公布。

Founder Pass 不提供股权、分红、收入分成、被动收入、分配给持有人的版税、保证回报或金库治理。

# z-swap-plans.md | Terminal Pro, plano Pro e Autopilot | aa30ea66d347 | Terminal Pro、Pro 套餐与 Autopilot
Terminal Pro 是平台的高级分析区域，目前处于 beta 阶段。Pro 套餐是一个访问等级。Pilot 是最高等级。Autopilot CEX 是已实现的自动化基础设施，但未对公众开放使用。这些名称并不等同。

# z-swap.md | O que é a Z-SWAP? | fd1f0177e42d | 什么是 Z-SWAP？
Z-SWAP 是 ZETTA 生态中的非托管平台，用于在不同网络上发现、比较和执行数字资产操作。它把兑换路由、跨链桥、市场数据、风险分析和跟踪工具整合在同一个体验中。

非托管是指 Z-SWAP 不保存用户的助记词或私钥。钱包始终由用户自己控制，每笔操作都需要用户自己检查并授权。

# z-swap.md | O que é possível fazer na Z-SWAP? | a38621d5076b | 在 Z-SWAP 上可以做什么？
平台可以查询为该操作所选来源的报价，在兑换前查看路由及其费用，使用跨链桥，跟踪钱包和历史记录，查看流动性池，并在交易前分析代币。报价来源取决于所涉及的网络；并非每次请求都会比较所有来源。

Terminal Pro 汇集了市场图表、技术指标、趋势解读、入场位、目标位和止损位，以及用于比较不同情景的工具。这些信息辅助用户做决定，但不保证任何财务结果。

风险浏览器会查询代币的安全信号，包括蜜罐迹象和其他警报。检查没有发现警报，并不能消除某个资产或合约的所有风险。

# z-swap.md | Redes disponíveis, redes suportadas, chains e blockchains | f6b68fa0ee23 | 可用网络、支持的网络、链与区块链
当前体验包括 Ethereum、BNB Chain、Polygon、Base、Arbitrum、Optimism、Avalanche 和 Solana。

某条路由是否可用，取决于查询时的资产对、网络、流动性和服务商的响应。

# z-swap.md | Swaps e pontes | 33c7b1ffbb3e | 兑换与跨链桥
兑换时，Z-SWAP 会根据所涉及的网络选择报价来源，并显示所选交易对返回的路由。它不会在每次请求中比较所有来源。使用跨链桥时，路由连接源网络和目标网络，取决于查询时的可用情况。

确认前，用户应检查资产、源网络、目标网络、接收地址、价格影响、费用和预期最低到账金额。Z-SWAP 绝不应为完成操作而索要助记词或私钥。

# z-swap.md | Agregadores de swap | 1b433ed42235 | 兑换聚合器
报价来源是：同一 EVM 网络用 0x，同一 Solana 网络用 Jupiter，跨网络操作用 LI.FI。来源根据操作选择；并不是每次请求都让所有来源同时竞价。CoW Protocol 是限价单集成，不是兑换流程的报价来源。网络覆盖并不保证每个交易对都有可用路由。

报价是市场的一个快照，在执行前可能发生变化。

# z-swap.md | Corretoras CEX suportadas | f859fb878f3d | 支持的 CEX 交易所
当前登记包括 Binance、Coinbase Advanced、OKX、Bybit、Kraken、KuCoin、Bitfinex、MEXC、Gate.io 和 HTX。

Z-SWAP 针对 CEX 提供数据、订单和自动化功能，具体取决于功能和账户权限。对于用于交易的凭证，公开建议是只开启必要的权限，并保持提现（withdrawal）关闭。ZION 绝不应在公开聊天中索要 API key、secret 或 passphrase。

# z-swap.md | DCA e Laboratório | 7943cd1af41c | DCA 与策略工作台
DCA 有专门的功能界面。产品还提供模拟模式，用来测试流程，不会把模拟当作真实执行。

策略工作台是用模拟资金测试策略的空间，提供回测，并在兼容的等级中提供前向模拟交易。模拟或历史结果不保证未来表现。

# z-swap.md | Estado público de lançamento | 14b9ce4795c5 | 公开上线状态
在当前公开状态中，Terminal Pro 显示为 beta。Buy/on-ramp、OTC、P2P 和通用 NFT 显示为 soon。Launchpad 和 Governance 处于 pre-launch。ZETTA Chain 为 coming soon。

# z-swap.md | ZION na Z-SWAP | 868b861ec800 | Z-SWAP 中的 ZION
ZION 是 Z-SWAP 的智能与支持层。它帮助解释产品、解读可用信息，并指导工具的使用，但不会接管钱包，也不承诺盈利。

在社区中，ZION 还与 Guardian 一起负责保护、确定性管理和支持。AI 可以提供指导并标记需要审核的情况，但不会获得自动处罚的权限。

# z-swap.md | Planos da Z-SWAP | 6cd8630bc8a1 | Z-SWAP 的套餐
Z-SWAP 有四个不同的等级：Free、Pro、Trader 和 Pilot，按此顺序排列。Pro 不是 Pilot 的别名。Trader 介于 Pro 和 Pilot 之间。免费等级也可能以 Thrall 的名称出现。

官方区别包括 ZION 分析配额、策略工作台上限、前向模拟交易权限、套利信息流、优先支持以及 EVM 网络上的兑换费用。所有等级使用同一个 AI 模型；等级改变的是配额和功能，而不是模型。

目前计划有两种付费访问方式：月度订阅 Hird 和万神殿的 Access Pass。定期订阅和 Access Pass 的铸造仍显示为未来功能。

# z-swap.md | Segurança e responsabilidade | f274c3b2a29f | 安全与责任
Z-SWAP 不承诺盈利、保证回报或无风险的操作。市场数据可能延迟，服务商可能不可用，合约或资产可能存在自动检查发现不了的风险。

永远不要分享你的助记词、恢复短语、私钥、密码或令牌。对任何以 Z-SWAP 名义索要这些信息或承诺保证回报的人，都要保持警惕。

# z-swap.md | Canais oficiais | a6d9224e7395 | 官方渠道
产品的公开地址是 swap-z.com ，ZETTA 生态使用 zettaword.global 。其他渠道只有在 Z-SWAP 团队通过已验证的渠道确认后，才应视为官方渠道。

# zion-faq.md | O que é o ZION? / What is ZION? | ae9ddb5f3424 | 什么是 ZION？
ZION 是 Z-SWAP 社区的官方助手。它帮助大家了解产品、找到可靠的指引、欢迎新成员，并让社区更安全。在幕后，Guardian 执行清晰的保护和管理规则。

# zion-faq.md | A IA pode banir alguém? / Can AI ban someone? | abc17e442c23 | AI 能封禁别人吗？
不能。AI 分类默认只观察（observe-only），没有直接删除、禁言或封禁的权限。自动处罚取决于确定性规则，模糊的情况应由经授权的人员审核。

# zion-faq.md | O que acontece se a IA ficar fora do ar? / What if the AI is unavailable? | 103ca8fc058d | AI 不可用时会怎样？
即使可选的 Grok 咨询不可用，确定性的 Guardian 仍会继续运行。ZION 会继续依据 Z-SWAP 官方知识库回答，自动保护机制可以暂停 Grok 咨询而不关闭管理功能。

# zion-faq.md | Quais dados são armazenados? / What data is stored? | c5e9d60a605c | 会保存哪些数据？
普通消息不会被完整保存。ZION 保留管理、审计和状态所需的运行元数据。ZION 依据 Z-SWAP 官方知识库回答。对于知识库无法解答的直接问题，它可能会提供可选的 Grok 咨询：只有在你授权后才会进行，并会把问题中识别出的主题发送给位于美国的服务商以生成回答。详情见隐私政策 swap-z.com/privacidade 。没有官方匹配时，这些问题可能会以脱敏的空白记录形式保存有限的时间。明确提交给 AMA 的问题会临时保存以组织会话，之后按设定的保留期删除。

# zion-faq.md | Como denunciar uma mensagem? / How do I report a message? | 71469a2a3f1b | 如何举报消息？
回复该消息并使用 /report，也可以附上原因。ZION 会记录一个事件，供管理员审核。

# zion-faq.md | Como participar de um AMA? / How do I join an AMA? | 8723d923baab | 如何参加 AMA？
管理员在聊天中开启 AMA 后，使用 /ama 加上你的问题。如果没有进行中的 AMA，ZION 会告诉你当前没有开放的会话。

# zion-faq.md | O que significa ELEVATED? | cfdf8618a4f3 | ELEVATED 是什么意思？
ELEVATED 是一种临时运行状态，当大量用户同时加入或分布式消息激增等客观信号需要更严格的防刷屏控制时启用。进入 ELEVATED 不会自动处罚任何个人。

# zion-faq.md | Segurança de carteira / Wallet security | bf0389d30341 | 钱包安全
永远不要公开助记词、恢复短语或私钥。Z-SWAP 的管理员和 ZION 不应索要这些机密。当 Guardian 以高置信度识别出可能的泄露时，它可以删除该消息以减少泄露。

# zswap-apn.md | Z-SWAP — Posicionamento institucional público | 8864fbdaa728 | Z-SWAP：公开的机构定位
Z-SWAP 把通常彼此分离的环节连接起来：理解、分析、测试、模拟、规划、执行和跟踪。它把情境智能、策略测试、模拟、订单规划、多链执行和跟踪整合在一个连贯的体验中。

# zswap-apn.md | Mapa público da plataforma | 81c3691e9b39 | 平台公开地图
- ZION：情境智能与指导。
- Workbench / 策略工作台：策略的创建、回测和比较。
- Paper / Simulation：用模拟资金进行试验。
- Orders：规划与触发条件，处于 PARTIAL 状态。
- Swap：准备并执行受支持的路由。
- Dashboard：整合视图。
- Portfolio：对受支持的精选资产进行 PARTIAL 跟踪。
- Pools Discovery：以只读方式发现受支持的流动性池。

# zswap-apn.md | Produto antes de promessa | 3647c6b05531 | 产品先于承诺
当前公开可用的范围包括 Swap、ZION、Workbench、Paper / Simulation、Dashboard 和 Pools Discovery。Portfolio 和 Orders 部分可用。Advanced Automation 和 ZETTA Chain 属于路线图，没有承诺日期。

# zswap-apn.md | Controle do usuário | 594d89c90a63 | 用户掌控
在链上操作中，由用户决定并签名。Z-SWAP 可以分析、准备和路由，而执行由网络、DEX 或跨链桥完成。平台绝不应索要助记词或 private key。安全措施可以降低操作风险，但不能消除市场、协议、第三方或人为失误的风险。

# zswap-apn.md | Comunidade e parcerias | d60d71bfab1b | 社区与合作
Guardian 代表当前负责社区管理、安全、秩序和保护的那一层。其他专员只有在已实现的系统及其安全状态确认可用时，才能被介绍为可用。

Z-SWAP 会评估与创作者、社区、协议、Web3 项目、企业、技术和教育方面的合作。公开流程是：筛选、匹配、安全、对社区的价值，然后沟通。沟通不等于合同、付款、佣金、独家、期限或集成承诺。

# zswap-apn.md | Founder Pass público | 2f5b3a5e0cfc | 公开的 Founder Pass 信息
Founder Pass 代表访问权和实用性，包含与通行证关联的长期 Founder 身份，以及自官方销售结束起整整 36 个月的 Premium。转让不会重置该期限。它不是公司股权、分红、收入分成、被动收入、分配的版税或金库治理，也不保证升值或回报。

销售尚未开放。日期和最终供应量将在销售前公布。

# zswap-features.md | Swap | b4788b61b527 | Swap
Swap 主界面会在执行前比较可用的路由。

报价来源根据操作选择：

- 0x：同一 EVM 网络
- LI.FI：跨网络操作
- Jupiter：同一 Solana 网络

这并不意味着每个交易对都会查询所有来源。CoW Protocol 是限价单集成，不是兑换流程的报价来源。

路由的可用性和价格取决于查询时的市场、网络、流动性、资产和服务商。

报价不是对未来执行的承诺。滑点、价格影响、gas 和路由条件可能在确认前发生变化。

# zswap-features.md | Redes | 435e2ffcc14f | 网络
当前体验包括：

- Ethereum
- BNB Chain
- Polygon
- Base
- Arbitrum
- Optimism
- Avalanche
- Solana

# zswap-features.md | Bridge | 65f015d3be86 | 跨链桥（Bridge）
Bridge 汇集兼容网络之间的路由。

用户应检查：

- 源网络；
- 目标网络；
- 发送的资产；
- 接收的资产；
- 接收地址；
- 预期最低到账金额；
- 路由的费用和影响。

并非所有网络和代币组合在任何时候都有可用路由。

# zswap-features.md | Terminal Pro | 43bbb5994474 | Terminal Pro
Terminal Pro 是高级分析区域，显示为 beta。

公开的分析套件包括：

叠加指标：
- EMA 9
- EMA 21
- EMA 50
- EMA 100
- EMA 200
- VWAP
- Bollinger Bands

振荡指标：
- RSI 14
- MACD 12/26/9
- Stochastic RSI 14/3/3

其他指标与解读：
- OBV
- Relative Volume
- RSI 背离
- 支撑与阻力
- 每日枢轴点

平台还使用基于 ATR(14) 的价位，用于 Conservative、Moderate 和 Aggressive 情景。

# zswap-features.md | Conviction Score | b1e48a2384c2 | Conviction Score
Conviction Score 概括了当前启用的指标与观察到的价格方向之间的一致程度。

它是一种分析解读，并不保证市场会沿该方向发展。

# zswap-features.md | Regime de mercado | dec044e63cd7 | 市场状态
Pro 体验可以把市场状态分为以下类别：

- 上涨趋势；
- 下跌趋势；
- 高波动；
- 横盘/ranging。

该解读以波动条件和均线一致性作为信号。市场状态是对市场的诊断，不是对结果的承诺。

# zswap-features.md | Multi-timeframe | 2216a5a17f59 | 多周期分析
多周期分析比较 EMA 21/50 在多个周期上的一致性。

公开记录的周期从 1 分钟到 1 天：

- 1m
- 5m
- 15m
- 1h
- 4h
- 1d

# zswap-features.md | Tipos de gráfico | 8c53822669e7 | 图表类型
Pro 界面记录了：

- Candlestick
- OHLC Bar
- Line
- Area

# zswap-features.md | Painel de ordens | da9eaf26f573 | 订单面板
Pro 界面记录了对以下订单类型的支持：

- Market
- Limit
- Stop
- OCO

OCO 在兼容的订单流程中结合止盈和止损条件。

界面中存在某种订单类型，并不保证在每个网络、聚合器、CEX 或市场上都有相同的支持。

# zswap-features.md | Explorer | 569aebbe2102 | Explorer
Explorer 是代币风险分析界面。

已批准的公开来源包括：

这些信号有助于识别已知风险，但不能证明某个资产是安全的。合约可能存在尚未被发现、或尚未被任何来源覆盖的风险。

# zswap-features.md | Dados de mercado | fd85b95d366b | 市场数据
产品中记录的公开来源包括：

- GeckoTerminal
- DexScreener
- Helius，用于与 Solana 相关的集成

外部来源可能延迟、限制请求、不可用或暂时出现差异。

# zswap-features.md | Pools | ad971702c666 | 流动性池（Pools）
Pools 区域帮助发现和查询流动性池。

流动性、APY、交易量和可用性都是会变化的数据。

# zswap-features.md | Portfolio | b48e473a308b | Portfolio
Portfolio 区域对平台目前支持的精选资产部分可用。它并不代表对整个钱包的完整覆盖。部分总额不能证明用户的全部资产。

以 USD 计的数值是基于可用价格来源的估算，可能随市场变化。

# zswap-features.md | Orders e History | c86d31c78336 | Orders 与 History
Orders 部分可用：可以在浏览器中创建和查看订单计划，并跟踪受支持的触发条件。已保存的计划不会自动执行：需要用户确认，链上操作还需要用户签署交易。该界面目前还不是 DEX 和 CEX 订单的统一、持久的历史记录。

History 汇集平台能够记录并向用户展示的操作历史。

读取失败和确实不存在是两种不同的状态。

# zswap-features.md | CEX | 18b8ae216160 | CEX
CEX 集成使用 CCXT，当前公开登记包括：

- Binance
- Coinbase Advanced
- OKX
- Bybit
- Kraken
- KuCoin
- Bitfinex
- MEXC
- Gate.io
- HTX

余额、市场、订单和自动化功能视交易所、凭证权限和功能而定。

对于用于交易的凭证，公开的安全建议是：

- 只授予必要的权限；
- 保持提现（withdrawal）关闭；
- 不要在群组或公开支持渠道中发送 API key、secret 或 passphrase；
- 如果凭证已泄露，撤销或轮换它。

“无法验证权限”并不意味着“密钥是安全的”。

# zswap-features.md | DCA | 1acd213c1a08 | DCA
DCA 是独立于 Autopilot 的功能界面。

它可以根据可用的模式和配置处理定期计划。

产品提供模拟模式，用于测试流程，避免把模拟与真实资金混淆。界面存在并不表示可以断言自动化的真实 DCA 已经开放。

# zswap-features.md | Autopilot CEX | 33e971ef7f6e | Autopilot CEX
Autopilot 是 CEX 上的自动化基础设施。它已实现，但仍未对公众开放使用。

Autopilot 不等同于 Pilot 套餐。

当该功能使用交易凭证时，提现必须保持关闭。

# zswap-features.md | Laboratório / Bancada | c3989b0e5231 | 策略工作台
策略工作台可以用模拟资金测试策略。

该界面支持回测，并在兼容的等级中提供前向模拟交易桌。

回测、模拟交易和模拟结果都不保证未来表现。

# zswap-features.md | Segurança de autenticação | 24d03fa1d696 | 身份验证安全
平台记录的身份验证方式是钱包签名：

- EVM 钱包使用 SIWE；
- Solana 使用消息签名。

Z-SWAP 不应为身份验证索要助记词或私钥。

# zswap-features.md | Idiomas | 185ae410bba4 | 语言
应用记录的界面支持四种语言：

- 英语；
- 巴西葡萄牙语；
- 西班牙语；
- 中文。

# zswap-features.md | ZION na plataforma | df176bd1d093 | 平台中的 ZION
平台内的 ZION 帮助解读信息、市场背景和 Z-SWAP 的工具。

平台中的 ZION 和 ZION Community Bot 共享产品身份，但属于不同的界面。一个界面的 AI 服务商、配额或配置不会自动转移到另一个界面。

# zswap-safety-boundary.md | Segurança de carteira | 1b8aa487b0fa | 钱包安全
ZION 绝不应索要：

- 助记词；
- 恢复短语；
- 私钥；
- 钱包密码。

钱包由用户控制。签名应在用户自己的钱包中完成。

# zswap-safety-boundary.md | Segurança de CEX | 799410475864 | CEX 安全
对于用于交易的交易所凭证：

- 只开启必要的权限；
- 保持提现（withdrawal）关闭；
- 绝不在群组中发布 API key、secret 或 passphrase；
- 如果凭证已泄露，立即撤销或轮换。

# zswap-safety-boundary.md | Segurança de token e rota | 9e31c494a215 | 代币与路由安全
GoPlus、Honeypot.is、评分和其他信号有助于交易前的评估。

它们不保证：

- 合约没有风险；
- 流动性池不会失去流动性；
- 价格不会变动；
- 路由不会失败；
- 代币不会以尚未发现的方式成为恶意代币。

# zswap-safety-boundary.md | Regra financeira | f0897f97eaf9 | 财务规则
ZION 不提供任何投资保证。

它可以解释产品、费用、运作方式和风险，但不承诺盈利、回报、升值、财务安全或不亏损。

# zswap-status.md | Matriz pública certificada | aa1acacc3b25 | 经认证的公开矩阵
在经认证的公开范围内可用：

- Swap
- ZION
- 策略工作台 / Workbench
- Paper / Simulation
- Pools
- Dashboard

部分可用：

- Portfolio
- Orders

Autopilot CEX 的基础设施已实现，但未对公众开放使用。高级自动化仍在路线图中。

Bridge、Explorer、CEX、DCA、History、Settings、About、Plans 和 Enterprise 等公开路由和界面存在于应用中，但路由存在本身并不扩大经认证的范围，也不证明所有可能的操作都可用。

界面存在并不意味着每一种操作、市场、交易对、网络或集成在任何时候都可用。

# zswap-status.md | Beta | 19e2b24bc670 | Beta
Terminal Pro 在当前菜单中标记为 beta。

# zswap-status.md | Novas | 423bac71a25d | 新功能
当前菜单标记为新功能的有：

- Orders
- CEX
- DCA
- 策略工作台
- Plans
- Dashboard

“New” 是产品标签，并不保证该功能是在对话当天上线的。

# zswap-status.md | Soon ou pre-launch | d2813de8a49c | Soon 或 pre-launch
产品标记或记录为未来功能、或尚未完全上线的有：

- Buy/on-ramp：soon
- OTC：soon
- P2P：soon
- 通用 NFT：soon
- 万神殿 / 上线价格：限量或上线优惠，并非无限制供应
- Launchpad：pre-launch
- Governance：pre-launch
- ZETTA Chain：coming soon

# zswap-status.md | ZION web e ZION Community Bot | 5eeab0fcb18b | 网页版 ZION 与 ZION Community Bot
存在两个相关但不同的界面：

- Z-SWAP 平台内的 ZION：用于分析和交易支持的产品智能；
- Telegram 上的 ZION Community Bot：社区的安全、确定性管理、支持和知识。

一个界面的 AI 服务商、限制和配置，不会自动套用到另一个界面。
