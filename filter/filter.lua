function tableToString(tbl)
  local result = {}
  for k, v in pairs(tbl) do
    local valueString
    if type(v) == "table" then
      valueString = tableToString(v)
    elseif type(v) == "string" then
      valueString = tostring(v)
      valueString = valueString:gsub("&nbsp;", " ")
    end
    if valueString and valueString ~= "" then
      table.insert(result, valueString)
    end
  end
  return table.concat(result, "\n")
end

function Table(el)
  if not el or (not el.headers or #el.headers == 0) and (not el.rows or #el.rows == 0) then
    return nil
  end

  local tbl = {}
  local colCount = 0
  if el.headers and #el.headers > 0 then
    colCount = #el.headers
  elseif el.rows and #el.rows > 0 then
    colCount = #el.rows[1]
  end
  if colCount == 0 then
    colCount = 1
  end

  local alignStr
  if colCount == 2 then
    alignStr = "p{0.38\\linewidth}p{0.58\\linewidth}"
  elseif colCount == 3 then
    alignStr = "p{0.30\\linewidth}p{0.30\\linewidth}p{0.30\\linewidth}"
  elseif colCount == 4 then
    alignStr = "p{0.15\\linewidth}p{0.25\\linewidth}p{0.25\\linewidth}p{0.25\\linewidth}"
  else
    local colWidth = 0.9 / colCount
    alignStr = string.rep("p{" .. colWidth .. "\\linewidth}", colCount)
  end

  table.insert(tbl, "\\vspace{12pt}")
  table.insert(tbl, "\\noindent")
  table.insert(tbl, "\\begin{longtable}{" .. alignStr .. "}")
  table.insert(tbl, "\\hline")

  local firstRow = el.rows[1]
  if firstRow and #firstRow > 1 then
    if el.headers and #el.headers > 0 then
      local headerRow = {}
      for _, cell in ipairs(el.headers) do
        local cellContent = pandoc.utils.stringify(cell) or ""
        table.insert(headerRow, "\\multicolumn{1}{c}{\\textbf{" .. cellContent .. "}}")
      end
      table.insert(tbl, table.concat(headerRow, " & ") .. " \\\\ \\hline")
    end
  end

  for i, row in ipairs(el.rows) do
    local rowContent = {}
    for _, cell in ipairs(row) do
      cellContent = tableToString(cell)
      if cellContent:find("\n") then
        table.insert(rowContent,
          "\\begin{minipage}[t]{\\linewidth}\\raggedright\\small\n\\begin{verbatim}\n" ..
          cellContent .. "\n\\end{verbatim}\n\\end{minipage}")
      else
        cellContent = cellContent:gsub("([%w%.]+)", "\\allowbreak %1")
        table.insert(rowContent, "\\small " .. cellContent)
      end
    end
    table.insert(tbl, table.concat(rowContent, " & ") .. " \\\\[4pt]")
    if i < #el.rows then
      table.insert(tbl, "\\hline")
    end
  end

  table.insert(tbl, "\\hline")
  table.insert(tbl, "\\end{longtable}")
  table.insert(tbl, "\\vspace{12pt}")

  return pandoc.RawBlock("latex", table.concat(tbl, "\n"))
end

function Div(el)
  local classes = el.classes or {}
  local alignment = nil

  for _, class in ipairs(classes) do
    if class == "hljs-center" or class == "center" then
      alignment = "Center"
      break
    elseif class == "hljs-right" or class == "right" then
      alignment = "FlushRight"
      break
    elseif class == "hljs-left" or class == "left" then
      alignment = "FlushLeft"
      break
    elseif class == "content" or class == "input" or class == "output" or class == "hint" then
      alignment = "FlushLeft"
      break
    end
  end

  if not alignment and el.attributes and el.attributes.style then
    local align_value = el.attributes.style:match("text%-align%s*:%s*(%w+)")
    if align_value == "center" then
      alignment = "Center"
    elseif align_value == "right" then
      alignment = "FlushRight"
    elseif align_value == "left" then
      alignment = "FlushLeft"
    end
  end

  if alignment then
    local result = {}
    table.insert(result, pandoc.RawBlock("latex", "\\begin{" .. alignment .. "}"))
    for _, block in ipairs(el.content) do
      table.insert(result, block)
    end
    table.insert(result, pandoc.RawBlock("latex", "\\end{" .. alignment .. "}"))
    return result
  end

  return el
end

function Para(el)
  for i, item in ipairs(el.content) do
    if item.t == "Span" and item.attributes["data-latex"] == "raw" then
      local latex_code = pandoc.utils.stringify(item)
      return pandoc.RawBlock("latex", latex_code)
    end
  end
  return el
end

function Span(el)
  if el.attributes["data-latex"] == "raw" then
    local latex_code = pandoc.utils.stringify(el)
    return pandoc.RawInline("latex", latex_code)
  end
  return el
end

function Header(el)
  local result = {}
  local align = nil

  if el.attributes and el.attributes.style then
    align = el.attributes.style:match("text%-align%s*:%s*(%w+)")
  end

  if align == "center" then
    table.insert(result, pandoc.RawBlock("latex", "\\begin{Center}"))
    table.insert(result, el)
    table.insert(result, pandoc.RawBlock("latex", "\\end{Center}"))
  elseif align == "right" then
    table.insert(result, pandoc.RawBlock("latex", "\\begin{FlushRight}"))
    table.insert(result, el)
    table.insert(result, pandoc.RawBlock("latex", "\\end{FlushRight}"))
  elseif align == "left" then
    table.insert(result, pandoc.RawBlock("latex", "\\begin{FlushLeft}"))
    table.insert(result, el)
    table.insert(result, pandoc.RawBlock("latex", "\\end{FlushLeft}"))
  else
    if el.level >= 2 then
      table.insert(result, pandoc.RawBlock("latex", "\\begin{FlushLeft}"))
      table.insert(result, el)
      table.insert(result, pandoc.RawBlock("latex", "\\end{FlushLeft}"))
    else
      table.insert(result, el)
    end
  end

  return result
end

return {
  {Span = Span},
  {Para = Para},
  {Header = Header},
  {Div = Div},
  {Table = Table}
}
