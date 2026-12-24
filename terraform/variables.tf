variable "container_name" {
  type        = string
  description = "Name of the nginx web server container."
  default     = "web-nginx"
}

variable "host_port_one" {
  type        = number
  description = "Host port mapped to the container's port 80."
  default     = 8080

  validation {
    condition     = var.host_port_one > 1024 && var.host_port_one <= 65535
    error_message = "host_port must be an unprivileged port between 1025 and 65535."
  }
}

variable "host_port_two" {
  type        = number
  description = "Host port mapped to the container's port 80."
  default     = 8081

  validation {
    condition     = var.host_port_two > 1024 && var.host_port_two <= 65535
    error_message = "host_port must be an unprivileged port between 1025 and 65535."
  }
}
