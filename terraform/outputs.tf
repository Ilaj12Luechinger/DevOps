output "web_url" {
  description = "URL where the web server serves index.html."
  value = {
    for name, container in docker_container.web :
    name => "http://localhost:${one(container.ports).external}"
  }
}
