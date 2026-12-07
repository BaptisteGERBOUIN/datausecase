FROM apache/spark:3.5.3-python3

USER root

ADD https://repo1.maven.org/maven2/org/apache/spark/spark-sql-kafka-0-10_2.12/3.5.3/spark-sql-kafka-0-10_2.12-3.5.3.jar /opt/spark/jars/
ADD https://repo1.maven.org/maven2/org/apache/spark/spark-token-provider-kafka-0-10_2.12/3.5.3/spark-token-provider-kafka-0-10_2.12-3.5.3.jar /opt/spark/jars/
ADD https://repo1.maven.org/maven2/org/apache/kafka/kafka-clients/3.4.1/kafka-clients-3.4.1.jar /opt/spark/jars/
ADD https://repo1.maven.org/maven2/org/apache/commons/commons-pool2/2.11.1/commons-pool2-2.11.1.jar /opt/spark/jars/
RUN chmod 644 /opt/spark/jars/spark-sql-kafka-0-10_2.12-3.5.3.jar /opt/spark/jars/spark-token-provider-kafka-0-10_2.12-3.5.3.jar /opt/spark/jars/kafka-clients-3.4.1.jar /opt/spark/jars/commons-pool2-2.11.1.jar

RUN pip3 install --no-cache-dir pytest==8.3.3 prometheus-client==0.21.0

RUN mkdir /app /checkpoints && chown spark:spark /app /checkpoints

ENV PYTHONPATH=/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.7-src.zip

USER spark
WORKDIR /app
COPY --chown=spark:spark transforms.py metrics.py streaming_job.py pytest.ini ./
COPY --chown=spark:spark tests ./tests

CMD ["sh", "-c", "exec /opt/spark/bin/spark-submit --master \"local[${SPARK_CORES:-2}]\" --driver-memory 1g --conf spark.jars.ivy=/tmp/.ivy /app/streaming_job.py"]
