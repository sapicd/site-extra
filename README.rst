site-extra
==========

sapic 图床（v2）的**站点外挂钩子**：左下角悬浮赞助入口 + 页脚友情链接。模块名
``site_extra``，目录与发行包名用连字符（``site-extra`` / ``sapic-site-extra``），
扩展类型是**纯界面钩子**（``kind: ui``），只有展示，不碰上传、存储与鉴权。

.. note::

   Python 模块名不能带连字符，所以 ``import`` 与后台「导入模块名」里都填
   ``site_extra``；``site-extra`` 只用于目录名和发行包名。

- 钩子名（模块名）：``site_extra``
- 发行包名：``sapic-site-extra``
- 扩展类型：纯界面钩子（只声明插槽，没有动作）
- 适用版本：sapic 2.x（Python >= 3.10）

插槽
----

- ``nav``\ ：**匿名可见**，渲染两块内容，配了哪块就显示哪块，全空则不渲染任何节点：

  - 赞助：``dock`` 节点，**左下角悬浮**。收起时只在屏幕左边缘留一行竖排文案，
    鼠标悬浮（或键盘聚焦 / 手机点击）向右展开面板，面板里是收款码图片；
    图片配了 ``sponsor_link`` 时整块可点跳转
  - 友情链接：页脚里的普通链接列表

配置
----

后台「钩子插件 → 配置」，全部是站点级配置（整站一份）：

- ``sponsor_text``\ ：悬浮手把上的竖排文案；留空但配了图片时显示「赞助」
- ``sponsor_link``\ ：点击展开后的图片跳转的地址（新窗口打开）；留空则图片只是展示
- ``sponsor_image``\ ：收款码或宣传图地址。**图片不占页面布局**，只在悬浮面板里按
  160px 高显示（宽度按原图比例），地址同样过宿主的链接校验
- ``friends``\ ：友情链接，每行一条 ``名称 | https://example.com``，最多 12 条。
  只写一个地址时，名称自动取域名

格式示例：

.. code-block:: text

    # 赞助
    喜欢就请作者喝杯咖啡
    （sponsor_image 填收款码地址，sponsor_link 可留空）

    # 友情链接
    sapic | https://github.com/sapicd/sapic
    Example Blog | https://blog.example.com

安装
----

- 正式版本

    `$ pip install -U sapic-site-extra`

- 本地开发

    `$ cd site-extra && pip install -U .`

然后在 **后台管理 → 钩子插件** 里导入模块名 ``site_extra``，安装后默认**未启用**
（``__state__ = "disabled"``），需要手动启用并填入配置。

依赖：只用 Python 标准库。

安全与限制
----------

- **所有链接与图片地址都由宿主清洗**：只允许 ``http(s)`` 或站内 ``/`` 开头，
  ``javascript:``、``data:``、协议相对地址（``//host``）会被直接丢掉，不会渲染；
  以 ``#`` 开头的行按注释忽略。
- 赞助图走 ``dock``：收起态只有一条竖排文字，图片在展开面板里，所以后台填多大尺寸的图
  都不会改变页面布局；图片高度固定 160px、宽度按原图比例，不需要单独配展示尺寸。
- 悬浮块自带 ``position: fixed``，放在 ``nav`` 插槽里也不会被页脚排版挤走；
  小屏没有 hover 时用手把上的键盘聚焦（点击）展开。
- 单块节点数量有上限（友链 12），避免把页脚挤爆；宿主还有总量与深度限制。
- 插槽是「每次请求实时渲染」，不缓存、不落库；配置改完刷新页面即可生效。
- 插件自带英文词表（``TRANSLATIONS``），sapic 前端按当前语言合并，站点不用自己准备译文。

测试
----

.. code-block:: bash

    $ cd site-extra && pytest -q

用例不依赖 sapic 与网络。若想把「节点能通过宿主清洗器」也验证一遍，把
``sapic/server`` 加进 ``PYTHONPATH``：

.. code-block:: bash

    $ PYTHONPATH=../sapic/server pytest -q

许可证
------

Apache 2.0，见 ``LICENSE``。
