# Steps of features/documents.feature.

Given("the living documents of the project") do
  @documents = Dir["*.md", "docs/**/*.md"].reject { |f| f.start_with?("docs/record/", "docs/journal") }
  raise "the project has no document" if @documents.empty?
end

When("each relative link in them is followed") do
  @dead = @documents.flat_map do |file|
    text = File.read(file, encoding: "UTF-8").gsub(/^ *(```|~~~).*?^ *\1/m, "").gsub(/`[^`\n]*`/, "")
    links = text.scan(/\]\(<?([^)\s>]+)>?(?:\s+"[^"]*")?\)/).flatten
    links.reject { |l| l.match?(/\A(#|\/|[a-z][a-z0-9+.-]*:)/i) }
         .reject { |l| File.exist?(File.join(File.dirname(file), l.sub(/#.*/, "").gsub("%20", " "))) }
         .map { |l| "#{file}: #{l}" }
  end
end

Then("every one leads to a file or a folder") do
  raise "dead links:\n#{@dead.join("\n")}" unless @dead.empty?
end
