#!/bin/bash
# usage: add_run_config.sh "Name" src/script.py "params"
f=".idea/runConfigurations/$(echo "$1" | tr ' ' '_').xml"
cat > "$f" <<XML
<component name="ProjectRunConfigurationManager">
  <configuration default="false" name="$1" type="PythonConfigurationType" factoryName="Python">
    <option name="PARENT_ENVS" value="true" />
    <option name="SDK_HOME" value="\$PROJECT_DIR\$/.venv/bin/python" />
    <option name="WORKING_DIRECTORY" value="\$PROJECT_DIR\$" />
    <option name="IS_MODULE_SDK" value="false" />
    <option name="ADD_CONTENT_ROOTS" value="true" />
    <option name="ADD_SOURCE_ROOTS" value="true" />
    <module name="Project04_FINAL" />
    <option name="SCRIPT_NAME" value="\$PROJECT_DIR\$/$2" />
    <option name="PARAMETERS" value="$3" />
    <option name="SHOW_COMMAND_LINE" value="true" />
    <option name="EMULATE_TERMINAL" value="true" />
    <option name="MODULE_MODE" value="false" />
    <method v="2" />
  </configuration>
</component>
XML
