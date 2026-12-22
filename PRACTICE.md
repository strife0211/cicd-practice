# CI/CD 复习练习

做过一遍 [README](README.md) 之后，用这份练习把忘掉的捡回来。

- 按顺序做，后面的题会用到前面的结果。
- 每题先自己想、自己动手，卡住了再点开答案。
- 这份文件先不要提交，练习 2 会把它一起提交上去。

## 固定流程（忘了就看这里）

每次改代码都走同一个流程，后面的练习只是在重复它：

**1. 在本地改**

```powershell
git switch main
git pull                                  # 先拿到最新的 main
git switch -c 分支名                       # 开一个新分支
# ……改代码……
.venv\Scripts\python -m ruff check .      # 本地先跑 lint
.venv\Scripts\python -m pytest -v         # 本地先跑测试
git add .
git commit -m "说明改了什么"
git push -u origin 分支名
```

**2. 在 GitHub 上合并、上线**

1. 开 Pull Request，等 lint、test、build 变绿（deploy 会跳过）
2. 点 **Merge pull request**，再点 **Delete branch**
3. 到 **Actions** 打开 main 上新的那次运行，点 **Review deployments** 批准
4. 刷新网站，确认改动上线了

**3. 回到本地收尾**

```powershell
git switch main
git pull
git fetch --prune                         # 清掉 GitHub 上已删除的分支记录
git branch -d 分支名
```

## 练习 0：热身

先不看资料，回答这五个问题：

1. lint 失败时，test、build、deploy 会运行吗？为什么？
2. 开 PR 时，哪个任务会被跳过？`ci.yml` 里哪一行决定的？
3. 只推送了分支、还没开 PR，流水线会运行吗？
4. 这个项目现在是持续**交付**还是持续**部署**？
5. 怎么知道线上网站跑的是哪个版本？

<details>
<summary>答案</summary>

1. 都不会。每个任务都用 `needs` 等前一个通过。
2. deploy。因为 `if: github.ref == 'refs/heads/main'`，PR 不在 main 上。
3. 不会。`on:` 里只有推送到 main、PR 和手动运行。
4. 持续交付。`github-pages` 环境设了 Required reviewers，上线前要你批准。
5. 看网页底部的版本号，它就是提交编号。

</details>

再清理一下以前留下的两个旧分支，它们都已经合并了：

```powershell
git fetch --prune
git branch -d add-power add-multiply-examples
git branch -a                             # 应该只剩 main 和 origin/main
```

## 练习 1：查一个真实的故障

你最后一次推送"再次修改TITLE"**没有上线**，网站现在还是旧标题。这不是编的题目，去查一查：

1. 到 Actions 打开那次运行，哪个任务失败了？
2. 点开失败的步骤，报错说缺了什么？
3. 线上是哪个提交？`git log --oneline -1` 显示的 main 又是哪个？
4. 提示：对比一下推送的日期和批准部署的日期。为什么会失败？

<details>
<summary>答案</summary>

1. 只有 **deploy** 失败，lint、test、build 都通过了。所以代码没问题，问题出在部署环节。
2. `No artifacts named "github-pages" were found`：找不到 build 打包好的网页。
3. 线上是 `aaf5883`，main 是 `2990b9b`，线上落后一个提交。
4. 11 月 13 日推送，11 月 16 日才批准。`upload-pages-artifact` 打的包**默认只保留 1 天**，
   批准的时候包已经过期被删了，deploy 没有东西可以发布。

</details>

**现在让它上线。** 那次运行已经超过 30 天，GitHub 不允许再点 Re-run，所以要重新跑一次：

1. **Actions → 左侧 CI/CD → Run workflow**，分支选 `main`
2. 等 build 完成后，**当天**就批准部署
3. 刷新网站：标题应该变成新的，底部版本号是 `2990b9b`

## 练习 2：修好故障的根源

练习 1 只是补救。下次再晚批准一天，还会失败。这次修 `ci.yml`，让打包文件保留 30 天。

走一遍**固定流程**，分支名用 `fix-artifact-retention`。要改的地方在 build 任务的「上传构建产物」那一步，
参数名叫 `retention-days`。

<details>
<summary>答案</summary>

```yaml
      - name: 上传构建产物
        uses: actions/upload-pages-artifact@v5
        with:
          path: site            # 把 site/ 文件夹打包，交给下面的 deploy 任务
          retention-days: 30    # 保留 30 天，晚点批准部署也不会过期（默认只有 1 天）
```

`retention-days` 要和 `path` 对齐，YAML 靠缩进判断层级。

</details>

**检查点**

- PR 里 deploy 显示为跳过
- 合并并批准后，网页底部的版本号和本地 `git pull` 之后 `git log --oneline -1` 的编号一样

## 练习 3：先写测试，再改代码

网站上 `3 × 4` 显示 `12`，`20 ÷ 5` 却显示 `4.0`。CI 全绿也没发现，因为**没有测试检查这件事**。

1. 开分支 `fix-number-format`，新建 `tests/test_build_site.py`：

   ```python
   from build_site import format_result


   def test_whole_number_has_no_decimal_point():
       assert format_result(4.0) == "4"


   def test_decimal_is_kept():
       assert format_result(2.5) == "2.5"
   ```

2. **先不写 `format_result`**，直接提交、推送、开 PR。预测一下：哪些任务会红？哪些会跳过？
3. 看懂报错之后，在 `build_site.py` 里写出 `format_result`，并在生成表格的地方用上它。
4. 本地通过后再推送一次。同一个 PR 会自动重新检查，变绿之后合并、批准。

<details>
<summary>答案</summary>

第 2 步：lint 通过，三个 test 都失败（`ImportError: cannot import name 'format_result'`），build 和 deploy 跳过。

第 3 步，在 `build_site.py` 的 `version_html` 前面加上：

```python
def format_result(value: float) -> str:
    """整数结果不显示小数点：4.0 显示成 4，2.5 保持不变。"""
    return str(int(value)) if value == int(value) else str(value)
```

再把 `build_html` 里的 `{result}` 改成 `{format_result(result)}`：

```python
        f"        <tr><td>{html.escape(expr)}</td><td>{format_result(result)}</td></tr>"
```

</details>

**检查点**：本地显示 `8 passed`，网站上 `20 ÷ 5` 显示 `4`。

## 练习 4：打开保护 main 的规则

你之前建过 `Ruleset 1`，但它的状态是 **Disabled**，所以一直没有生效。

1. **Settings → Rules → Rulesets → Ruleset 1**，把 **Enforcement status** 改成 **Active**，保存
2. 试着绕过流程，直接往 main 推一个空提交：

   ```powershell
   git switch main
   git pull
   git commit --allow-empty -m "测试：直接推送 main"
   git push
   ```

推送应该被拒绝。想一想：为什么这个提交过不了规则？

<details>
<summary>答案</summary>

规则要求 `lint` 和三个 `test` 检查都通过，才能进 main。这个提交刚在你电脑上产生，从来没跑过 CI，所以被拒绝。
以后改 main 只能走 PR。

撤掉本地这个空提交（`--soft` 不会动你的文件）：

```powershell
git reset --soft HEAD~1
git status                                # 应该显示和 origin/main 一致
```

如果推送居然成功了，检查规则是不是真的保存成了 Active，以及 **Bypass list** 里有没有你自己。

</details>

## 练习 5：事故演练（不看固定流程）

把前面的全部串起来。这次尽量**不看上面的步骤**：

1. 把 `TITLE` 改成一个明显写错的标题，通过 PR 上线
2. 在网站上看到错误的标题：假装这是用户报告的事故
3. **回滚**：让网站恢复成原来的标题。现在 main 不能直接推送了，README 练习 9 的 `git revert` 加 `git push` 行不通，怎么办？

<details>
<summary>答案</summary>

打开刚才合并的那个 PR，点页面下方的 **Revert** 按钮。GitHub 会自动生成一个"反向"的 PR。
等检查变绿，合并，批准部署，网站就恢复了。

回滚也要经过 lint → test → build → deploy，所以回滚本身也是被检查过的。

</details>

## 自我检查

能不看资料做到这些，就算真的学会了：

- [ ] 说出 lint、test、build、deploy 各做什么，谁等谁
- [ ] 从开分支到网站更新，独立走完一遍
- [ ] 流水线变红时，找到失败的任务和步骤，读懂报错
- [ ] 说出线上现在是哪个版本
- [ ] 上线出错时，通过 PR 回滚
