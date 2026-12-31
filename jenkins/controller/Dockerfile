# Jenkins controller: web UI, scheduling and credentials. It runs no builds itself.
FROM jenkins/jenkins:2.580.3-lts-jdk21

# The setup wizard is not needed: jenkins.yaml configures everything.
ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false" \
    CASC_JENKINS_CONFIG=/usr/share/jenkins/jenkins.yaml

COPY plugins.txt /usr/share/jenkins/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/plugins.txt

COPY jenkins.yaml /usr/share/jenkins/jenkins.yaml
